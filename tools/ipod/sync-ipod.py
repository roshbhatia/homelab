"""Sync /music to a Rockbox iPod, moving only the bytes that actually changed.

WHY NOT `rsync -a --delete`

Filenames on the iPod do not all match the library. Lidarr's renameTracks was
turned on partway through, and a transcode pass rewrote a large part of the
library to 320 kbps MP3, changing file sizes. rsync --fuzzy cannot help: it only
looks for a basis file inside the destination directory it is already writing
into, so anything that moved between directories reads as brand new. Content
hashing cannot help either — reading the whole iPod at its measured 15 MB/s takes
15 hours, nearly as long as the 23-hour full recopy it would be avoiding.

WHAT THIS DOES INSTEAD

File size is a near-unique fingerprint for MP3s and costs nothing to read: it is
directory metadata, so 80,000 files take under a minute. Size alone collides 2.23%
of the time on this library; (artist folder, size) collides 0.71%. Measured, not
assumed. Ambiguous keys — more than one file on either side — are copied rather
than renamed, because guessing there silently pairs two unrelated tracks that
happen to be the same length.

Measured against the real device: 6,389 files on the iPod are at the old flat
Music/<Artist>/<track> path and 74,281 are already nested the same way the library
is. So most of the work is genuinely new content, not restructuring:

  already correct   ~52,000 files      no action at all
  rename in place     ~5,000 files     0 bytes moved (vfat renames a dir entry)
  copy across        ~23,600 files     about 7.5 h at the measured 9.6 MB/s
  delete             ~24,600 files     reclaims the space the copies need

TRANSCODE ON WRITE

The library still holds 1,214 FLAC because acquisition keeps landing lossless and
the in-place transcode job has not run again yet. Rather than block the sync on
another transcode pass over /music, lossless sources are encoded to 320 kbps MP3
on the way to the device. This is strictly better than a pre-pass:

  - it writes FEWER bytes to the iPod, so the copy finishes sooner
  - it does not touch /music, so it does not compete with acquisition and imports
    for the SMR drive that is already the pipeline's bottleneck
  - the library keeps its lossless copies until the real transcode job runs

The ffmpeg invocation is copied verbatim from manifests/lidarr/normalize-library-
job.yaml. That is deliberate: same encoder, same flags, same output size, so when
the library transcode does eventually run, the files it produces match what is
already on the device and do not re-copy.

Only LOSSLESS sources are converted, matching that job's LOSSLESS_EXTS. Lossy
non-MP3 files (ogg, opus, AAC) are left alone — Rockbox plays them natively, and
re-encoding lossy to lossy loses a generation for nothing.

USAGE
    uv run --script sync-ipod.py plan     # write the plan, touch nothing
    uv run --script sync-ipod.py apply    # execute it
Run ON __HOMELAB_SITE_SITE_HOST_3__, or over ssh; both paths must be local to the same host.

Run `plan` again immediately before `apply`. A plan built while acquisition or a
transcode is still writing to /music is already stale.
"""
import argparse
import collections
import concurrent.futures as futures
import json
import os
import shutil
import subprocess
import sys
import unicodedata

LIB = "/storage/services/lidarr/music"
IPOD = "/mnt/ipod/Music"
PLAN = "/tmp/ipod-sync-plan.json"
STAGE = "/storage/tmp/ipod-transcode"
CACHE = "/storage/tmp/ipod-transcode-cache.json"

AUDIO = (".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".ape", ".wv",
         ".aiff", ".aif")
LOSSLESS = {".flac", ".ape", ".wv", ".wav", ".aiff", ".aif"}
LOSSLESS_CODECS = {"alac", "flac", "wavpack", "ape", "pcm_s16le", "pcm_s24le"}
FFMPEG_WORKERS = 4

def is_lossless(path, ext):
    if ext in LOSSLESS:
        return True
    if ext != ".m4a":
        return False
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "quiet", "-select_streams", "a:0",
             "-show_entries", "stream=codec_name", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30).stdout.strip()
        return out in LOSSLESS_CODECS
    except Exception:
        return False

_VFAT_BAD = str.maketrans({c: "_" for c in '"*/:<>?\\|'})

def vfat_safe(name):
    return name.translate(_VFAT_BAD).rstrip(". ") or "_"

def artist_key(name):
    """Fold an artist folder name into a comparable key.

    The destination is vfat, which is CASE-INSENSITIVE, but Python string keys
    are not. Eleven artists are spelled differently in the two trees — 'Vainica
    Doble' vs 'vainica doble', 'My Bloody Valentine' vs 'my bloody valentine',
    'Charli xcx' vs 'Charli XCX'. Every one produced zero key matches, so all
    2,029 of their files were planned as delete-then-recopy even though the two
    paths name the SAME directory on the device. Pure churn, and it is why files
    kept reappearing as "new" run after run.

    NFKC also folds Unicode look-alikes: 'μ-Ziq' with GREEK SMALL LETTER MU
    against 'µ-Ziq' with MICRO SIGN, and the several dash characters Lidarr and
    Soulseek disagree about.

    Used for MATCHING only. Real paths keep their original spelling, so nothing
    is renamed just to satisfy the key.
    """
    return unicodedata.normalize("NFKC", name).casefold()

def visible_dirs(dirs, root, base):
    """Drop control directories WITHOUT dropping albums whose title starts a dot.

    The naive `not d.startswith(".")` filter cost 188 tracks. It was meant to skip
    .trash, .trash-merge and .stray-playlists, but it also skipped every album
    whose name begins with an ellipsis:

        Metallica/...And Justice for All (Remastered Deluxe Box Set)   166 files
        Duke Ellington & His Famous Orchestra/...And His Mother Called Him Bill
        Jesus Piece/...So Unknown

    The Metallica box set had sat in the library for four weeks and had never once
    been synced, silently, because of a one-line filter.

    Control directories only ever live at the TOP level of the tree being walked,
    so restrict the rule to that depth. An album folder is always at least one
    level down and is never skipped for its name.
    """
    if os.path.normpath(root) != os.path.normpath(base):
        return dirs
    return [d for d in dirs if not d.startswith(".")]

def scan_ipod():
    """(artist, size) -> [paths]. Metadata only; never reads file contents."""
    out = collections.defaultdict(list)
    for root, dirs, files in os.walk(IPOD):
        dirs[:] = visible_dirs(dirs, root, IPOD)
        for f in files:
            if not f.lower().endswith(AUDIO):
                continue
            p = os.path.join(root, f)
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            artist = os.path.relpath(p, IPOD).split(os.sep)[0]
            out[(artist_key(artist), size)].append(p)
    return out

def scan_lib():
    """Split the library into pass-through files and lossless ones to encode.

    Returns (direct, lossless, errors). The error list matters: unlike the same
    pattern in scan_ipod, swallowing a stat failure HERE fails unsafe.

    A transient OSError — ZFS hiccup, Lidarr renaming the file mid-walk — drops
    that track from the library index. Its key then no longer exists on the
    library side, so the device's perfectly good copy lands in `set(ipod) -
    common` and gets DELETED, with no copy queued to replace it, because the
    library side never knew about it. A momentary read glitch turns into
    permanent data loss on the device.

    scan_ipod's identical-looking `except OSError` is safe by contrast: a file it
    cannot stat simply never enters `deletes`.
    """
    direct = collections.defaultdict(list)
    lossless = []
    errors = []
    for root, dirs, files in os.walk(LIB):
        dirs[:] = visible_dirs(dirs, root, LIB)
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in AUDIO:
                continue
            p = os.path.join(root, f)
            try:
                size = os.path.getsize(p)
            except OSError as e:
                errors.append(f"{p}: {e}")
                continue
            artist = artist_key(vfat_safe(os.path.relpath(p, LIB).split(os.sep)[0]))
            if is_lossless(p, ext):
                lossless.append([p, size, artist])
            else:
                direct[(artist, size)].append(p)
    return direct, lossless, errors

def dest_of(src):
    rel = os.path.relpath(src, LIB)
    return os.path.join(IPOD, *[vfat_safe(c) for c in rel.split(os.sep)])

def same_recording(a, b, n=32768):
    """Compare a chunk from the MIDDLE of two files of equal size.

    (artist, size) collides 0.71% of the time. The 1:1 guard removes the
    multi-candidate case but not this one: if exactly one device track and one
    library track share an artist and a byte count while being different
    recordings, the device file gets renamed to the other track's name. The
    result is track A's audio sitting under track B's title, track B never
    copied because its key looks satisfied, and nothing raising an error.

    Sampling the midpoint rather than the head is deliberate. MP3 headers carry
    ID3 tags that Lidarr rewrites, so identical recordings routinely differ in
    their first bytes — comparing heads would demote most renames to full copies
    and throw away the whole point of renaming. Audio data at the midpoint is
    identical for the same encode regardless of tagging.

    Costs one seek and 32 KB per side, only for rename candidates. At ~5,000
    candidates that is under a minute against a silent corruption path.
    """
    try:
        off = max(0, os.path.getsize(a) // 2 - n // 2)
        with open(a, "rb") as fa, open(b, "rb") as fb:
            fa.seek(off); fb.seek(off)
            return fa.read(n) == fb.read(n)
    except OSError:
        return False

def build_plan():
    print("scanning library…", flush=True)
    direct, lossless, scan_errors = scan_lib()
    n = sum(len(v) for v in direct.values())
    print(f"  {n} pass-through, {len(lossless)} lossless to encode", flush=True)

    if scan_errors:
        for e in scan_errors[:10]:
            print(f"  scan error: {e}")
        sys.exit(f"{len(scan_errors)} library files could not be read. A file "
                 "missing from the scan is planned as a delete on the device, so "
                 "this refuses to continue. Re-run when the library is quiet.")
    if n + len(lossless) < 50_000:
        sys.exit(f"library scan returned only {n + len(lossless)} tracks — refusing "
                 f"to plan against it. Check that {LIB} is mounted and populated.")

    print("scanning ipod…", flush=True)
    ipod = scan_ipod()
    print(f"  {sum(len(v) for v in ipod.values())} files", flush=True)

    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

    renames, copies, deletes, transcodes = [], [], [], []
    keep = set()

    common = set(direct) & set(ipod)
    mislabel_avoided = 0
    for k in common:
        if len(direct[k]) == 1 and len(ipod[k]) == 1:
            src, dst = ipod[k][0], dest_of(direct[k][0])
            if src == dst or same_recording(src, direct[k][0]):
                keep.add(dst)
                if src != dst:
                    renames.append([src, dst])
            else:
                mislabel_avoided += 1
                copies.append([direct[k][0], dst])
                deletes.append(src)
        else:
            copies += [[p, dest_of(p)] for p in direct[k]]
            deletes += ipod[k]
    for k in set(direct) - common:
        copies += [[p, dest_of(p)] for p in direct[k]]
    for k in set(ipod) - common:
        deletes += ipod[k]

    for src, size, _artist in lossless:
        dst = os.path.splitext(dest_of(src))[0] + ".mp3"
        hit = cache.get(src)
        if hit and hit[0] == size and os.path.exists(dst) \
                and os.path.getsize(dst) == hit[1]:
            keep.add(dst)
        else:
            transcodes.append([src, dst])

    deletes = [p for p in deletes if p not in keep]

    bad = [d for _, d in renames + copies + transcodes
           if set(os.path.relpath(d, IPOD)) & set('"*:<>?\\|')]
    if bad:
        sys.exit(f"{len(bad)} destinations still contain characters vfat rejects, "
                 f"e.g. {bad[0]} — vfat_safe() is not being applied somewhere")

    def total(paths):
        return sum(os.path.getsize(p) for p in paths if os.path.exists(p))

    copy_bytes = total([s for s, _ in copies])
    enc_bytes = total([s for s, _ in transcodes]) // 3
    delete_bytes = total(deletes)
    st = os.statvfs(IPOD)
    free = st.f_bavail * st.f_frsize

    plan = {"renames": renames, "copies": copies, "deletes": deletes,
            "transcodes": transcodes, "copy_bytes": copy_bytes,
            "enc_bytes": enc_bytes, "delete_bytes": delete_bytes}
    json.dump(plan, open(PLAN, "w"))

    if mislabel_avoided:
        print(f"  {mislabel_avoided:,} size collisions caught by content check "
              "(copied instead of renamed)")
    print(f"\n  RENAME in place : {len(renames):,} files, 0 bytes moved")
    print(f"  COPY across     : {len(copies):,} files, {copy_bytes/2**30:.0f} GiB")
    print(f"  TRANSCODE       : {len(transcodes):,} lossless -> ~{enc_bytes/2**30:.0f} GiB mp3")
    print(f"  DELETE from ipod: {len(deletes):,} files, {delete_bytes/2**30:.0f} GiB")
    print(f"  write time at 9.6 MB/s: {(copy_bytes+enc_bytes)/2**20/9.6/3600:.1f} h")

    headroom = free + delete_bytes - copy_bytes - enc_bytes
    print(f"\n  free now {free/2**30:.0f} GiB, after this plan {headroom/2**30:.0f} GiB")
    if headroom < 5 * 2**30:
        print("  WARNING: under 5 GiB of headroom. Prune the library before applying.")
    print(f"\n  plan written to {PLAN}")
    return plan

def encode(src, dst):
    """FLAC/ALAC -> 320 kbps MP3, into staging on the pool rather than the iPod.

    ffmpeg writing directly to vfat over USB is slow and leaves a partial file
    behind if it dies. Encoding to the pool first also lets several encodes run
    while the copy loop is still busy with pass-through files.

    Flags are verbatim from manifests/lidarr/normalize-library-job.yaml so the
    output matches what the library transcode will later produce.
    """
    tmp = os.path.join(STAGE, f"{abs(hash(src))}.mp3")
    subprocess.check_call(
        ["ffmpeg", "-i", src, "-map", "0:a", "-map", "0:v?",
         "-ab", "320k", "-codec:v", "copy", "-map_metadata", "0",
         "-id3v2_version", "3", "-y", tmp],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    return src, tmp, dst

def copy_one(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".part"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)

def apply_plan():
    if not os.path.exists(PLAN):
        sys.exit("no plan; run `plan` first")
    plan = json.load(open(PLAN))

    st = os.statvfs(IPOD)
    headroom = (st.f_bavail * st.f_frsize + plan.get("delete_bytes", 0)
                - plan["copy_bytes"] - plan.get("enc_bytes", 0))
    if headroom < 5 * 2**30:
        sys.exit(f"only {headroom/2**30:.0f} GiB headroom after this plan; refusing "
                 "to start a copy that would run the device out of space")

    os.makedirs(STAGE, exist_ok=True)
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

    for root, dirs, files in os.walk(IPOD):
        dirs[:] = visible_dirs(dirs, root, IPOD)
        for f in files:
            if f.endswith(".part"):
                try:
                    os.remove(os.path.join(root, f))
                except OSError:
                    pass
    for f in os.listdir(STAGE):
        try:
            os.remove(os.path.join(STAGE, f))
        except OSError:
            pass

    pool = futures.ThreadPoolExecutor(max_workers=FFMPEG_WORKERS)
    pending = [pool.submit(encode, s, d) for s, d in plan.get("transcodes", [])]
    if pending:
        print(f"encoding {len(pending):,} lossless files in the background…", flush=True)

    fails = 0

    print(f"deleting {len(plan['deletes']):,}…", flush=True)
    d = 0
    for p in plan["deletes"]:
        try:
            os.remove(p); d += 1
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"  delete failed {p}: {e}", flush=True)
            fails += 1
    print(f"  deleted {d:,}", flush=True)

    print(f"renaming {len(plan['renames']):,}…", flush=True)
    r = 0
    for src, dst in plan["renames"]:
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.exists(dst):
                os.rename(src, dst); r += 1
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"  rename failed {src}: {e}", flush=True)
            fails += 1
    print(f"  renamed {r:,}", flush=True)

    print(f"copying {len(plan['copies']):,}…", flush=True)
    c = 0
    for i, (src, dst) in enumerate(plan["copies"], 1):
        try:
            copy_one(src, dst); c += 1
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"  copy failed {src}: {e}", flush=True)
            fails += 1
        if i % 500 == 0:
            print(f"  {i:,}/{len(plan['copies']):,}", flush=True)
    print(f"  copied {c:,}", flush=True)

    if pending:
        print(f"writing {len(pending):,} encoded files…", flush=True)
        t = 0
        for fut in futures.as_completed(pending):
            try:
                src, tmp, dst = fut.result()
            except Exception as e:
                print(f"  encode failed: {e}", flush=True)
                fails += 1
                continue
            try:
                copy_one(tmp, dst)
                cache[src] = [os.path.getsize(src), os.path.getsize(dst)]
                t += 1
                if t % 25 == 0:
                    json.dump(cache, open(CACHE, "w"))
            except OSError as e:
                print(f"  write failed {dst}: {e}", flush=True)
                fails += 1
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
        print(f"  encoded and wrote {t:,}", flush=True)
        json.dump(cache, open(CACHE, "w"))
    pool.shutdown()

    sync_cover_art()
    prune_dead_dirs()
    if fails:
        print(f"SYNC_INCOMPLETE  {fails:,} operations failed", flush=True)
        sys.exit(1)
    print("SYNC_DONE", flush=True)

COVER_NAMES = ("cover.jpg", "folder.jpg", "cover.png", "front.jpg", "album.jpg")

def sync_cover_art():
    """Copy one cover image per album that has audio on the device.

    The original tool indexed audio extensions only, so it never copied art at
    all. Measured after the first full run: the library had art for 76.2% of
    albums and the device for 56.3% — and that 56% was residue from older manual
    syncs, not anything this tool did. Every album it brought over arrived bare.

    Only one image per album is copied. Lidarr leaves cover.1.jpg, cover.2.jpg and
    similar duplicates around, and they cost space on a device that has none to
    spare while Rockbox reads only the first match.
    """
    copied = skipped = 0
    for root, dirs, files in os.walk(LIB):
        dirs[:] = visible_dirs(dirs, root, LIB)
        if not any(f.lower().endswith(AUDIO) for f in files):
            continue
        art = next((f for n in COVER_NAMES for f in files if f.lower() == n), None)
        if not art:
            continue
        rel = os.path.relpath(root, LIB)
        dst_dir = os.path.join(IPOD, *[vfat_safe(c) for c in rel.split(os.sep)])
        if not os.path.isdir(dst_dir):
            continue
        src = os.path.join(root, art)
        dst = os.path.join(dst_dir, "cover.jpg")
        try:
            if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src):
                skipped += 1
                continue
            copy_one(src, dst)
            copied += 1
        except OSError as e:
            print(f"  art failed {src}: {e}", flush=True)
            fails += 1
    print(f"  cover art: {copied:,} copied, {skipped:,} already current", flush=True)

def prune_dead_dirs():
    """Remove directories that no longer hold any audio, and their leftovers.

    Two bugs this replaces, both found on the device after the first full run:

    1. The old version walked once with topdown=False and removed a directory
       only if `dirs` and `files` were both empty. But os.walk captures a
       directory's child list BEFORE any of them are deleted, so a parent whose
       children all got removed during the same walk still looked non-empty and
       was skipped. Result: 33 orphaned artist folders, including artists that
       had been pruned from the library entirely. Looping until nothing changes
       is what makes the removal cascade.

    2. Deletes only ever contained audio, because scan_ipod indexes audio
       extensions alone. Cover art, .lrc and .nfo files from pruned albums were
       therefore never removed — 1,338 art-only directories survived. A folder
       with no audio anywhere beneath it is useless on a music player, so it goes
       whole rather than file by file.
    """
    def under_dotdir(path):
        rel = os.path.relpath(path, IPOD)
        return rel.split(os.sep)[0].startswith(".")

    dead = 0
    for root, dirs, files in os.walk(IPOD, topdown=False):
        if root == IPOD or under_dotdir(root):
            continue
        has_audio = any(f.lower().endswith(AUDIO)
                        for _r, _d, fs in os.walk(root) for f in fs)
        if not has_audio:
            try:
                shutil.rmtree(root)
                dead += 1
            except OSError:
                pass
    while True:
        removed = 0
        for root, dirs, files in os.walk(IPOD, topdown=False):
            if root == IPOD or under_dotdir(root):
                continue
            if not os.listdir(root):
                try:
                    os.rmdir(root); removed += 1
                except OSError:
                    pass
        dead += removed
        if not removed:
            break
    print(f"  pruned {dead:,} directories with no audio", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["plan", "apply"])
    a = ap.parse_args()
    build_plan() if a.mode == "plan" else apply_plan()
