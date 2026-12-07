import os, subprocess, json, sys, urllib.request, urllib.error

MUSIC_DIR   = "/music"
MIN_BITRATE = 290_000   # bps — catches everything below 320k
AUDIO_EXTS  = {".mp3", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".wma",
               ".ape", ".wv", ".wav", ".aiff", ".aif"}
LOSSLESS_EXTS = {".flac", ".ape", ".wv", ".wav", ".aiff", ".aif"}
LOSSLESS_CODECS = {"flac", "alac", "ape", "wavpack", "pcm_s16le", "pcm_s24le"}
QUARANTINE  = "/music/.below-320"
LIDARR_BASE = "http://lidarr.lidarr.svc.cluster.local:8686"
LIDARR_KEY  = os.environ.get("LIDARR_API_KEY", "")

try:
    subprocess.check_output(["ffprobe", "-version"], stderr=subprocess.DEVNULL, timeout=5)
except Exception as e:
    print(f"FATAL: ffprobe not available: {e}")
    sys.exit(2)

def get_audio_info(path):
    """Returns (codec, bitrate). Returns (None, None) on probe failure — caller must NOT delete."""
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_streams", "-show_format", path],
            stderr=subprocess.DEVNULL, timeout=20
        )
        data = json.loads(out)
        stream = next((s for s in data.get("streams", [])
                       if s.get("codec_type") == "audio"), None)
        if not stream:
            return None, None
        bitrate = int(stream.get("bit_rate") or
                      data.get("format", {}).get("bit_rate", 0))
        return stream.get("codec_name", ""), bitrate
    except Exception as e:
        print(f"  ffprobe error {path}: {e}")
        return None, None  # unknown — do not delete

def is_lossless(ext, path):
    if ext in LOSSLESS_EXTS:
        return True
    if ext in (".m4a", ".mp4"):
        codec, _ = get_audio_info(path)
        return codec in LOSSLESS_CODECS
    return False

def quarantine(path):
    """Move a below-320 lossy file aside, preserving its position in /music."""
    rel = os.path.relpath(path, MUSIC_DIR)
    dest = os.path.join(QUARANTINE, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        base, e = os.path.splitext(dest)
        n = 1
        while os.path.exists(f"{base}_{n}{e}"):
            n += 1
        dest = f"{base}_{n}{e}"
    os.rename(path, dest)
    return dest

def get_duration(path):
    """Seconds of audio, or None if it cannot be determined."""
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", path],
            stderr=subprocess.DEVNULL, timeout=20
        )
        d = json.loads(out).get("format", {}).get("duration")
        return float(d) if d else None
    except Exception:
        return None

MIN_SIZE_RATIO = 0.85

def rm(path):
    """Delete, tolerating the file already being gone.

    Four things touch /music concurrently: sharded copies of this job, Lidarr's
    importer, the staging importer and the pruner. A scan-then-delete window is
    unavoidable, so a missing file is a normal outcome rather than an error.
    Three of four shards died at an unguarded os.remove on a path another
    worker had already converted.
    """
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except OSError as e:
        print(f"  remove failed {path}: {e}")
        return False

def flush_to_disk(path):
    """Force the transcode onto the platter before its source is deleted.

    Verification alone is not enough. It reads back through the page cache, so
    a freshly written MP3 verifies perfectly while its bytes are still only in
    RAM. Delete the FLAC at that moment and lose power, and the writeback never
    happens: the source is gone and the replacement is a truncated file whose
    header still claims the full duration.

    That is not hypothetical. The host lost power mid-run on 2026-07-29 and left
    behind MP3s of 36 KB claiming 463 seconds, with no FLAC beside them.

    fsync on the file commits the data; fsync on the directory commits the name.
    Both are needed, and both must happen before any deletion.
    """
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        dfd = os.open(os.path.dirname(path), os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        return True
    except OSError as e:
        print(f"  fsync failed for {path}: {e}")
        return False

def transcode_is_sound(src, dst):
    """Is dst a complete transcode of src? Deletion of src depends on this.

    A zero exit from ffmpeg is not proof the output is whole: a full disk or a
    truncated write leaves a short but syntactically valid MP3, and the source
    is deleted on the next line with no way back. This job already destroyed
    1,142 FLACs in one night.

    Comparing durations does NOT work, and that was measured, not assumed.
    Truncating a real 257.4s transcode to a third of its bytes left ffprobe
    still reporting 257.4s, because it reads duration from the MP3 header
    rather than by decoding. All three test files passed a duration check
    while being two-thirds destroyed.

    What does work is comparing actual bytes against the bytes the file's own
    bitrate and duration imply. The same truncation drops that ratio from 1.00
    to 0.33. A full decode is run as well, since it catches corruption that
    happens to preserve length.
    """
    try:
        if not os.path.exists(dst) or os.path.getsize(dst) < 4096:
            return False, "output missing or too small"
        codec, bitrate = get_audio_info(dst)
        if not codec:
            return False, "output does not probe as audio"
        dd = get_duration(dst)
        if not dd or not bitrate:
            return False, "duration or bitrate unavailable"
        expected = bitrate / 8.0 * dd
        ratio = os.path.getsize(dst) / expected if expected else 0
        if ratio < MIN_SIZE_RATIO:
            return False, f"truncated: {ratio:.2f} of expected bytes"
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", dst,
                            "-map", "0:a:0", "-f", "null", "-"],
                           capture_output=True, timeout=300)
        if r.returncode != 0 or r.stderr.strip():
            return False, f"decode errors: {r.stderr.decode()[:60].strip()}"
        return True, ""
    except Exception as e:
        return False, f"verify error: {e}"

def convert_flac_to_mp3(flac_path):
    mp3_path = os.path.splitext(flac_path)[0] + ".mp3"
    if os.path.exists(mp3_path):
        return "EXISTS"
    try:
        subprocess.check_call(
            ["ffmpeg", "-i", flac_path,
             "-map", "0:a", "-map", "0:v?",
             "-ab", "320k", "-codec:v", "copy",
             "-map_metadata", "0", "-id3v2_version", "3", "-y", mp3_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300
        )
        return mp3_path
    except Exception as e:
        print(f"  ffmpeg failed {flac_path}: {e}")
        if os.path.exists(mp3_path):
            rm(mp3_path)
        return None

converted = deleted = kept = errors = skipped_convert = quarantined = 0

for root, dirs, files in os.walk(MUSIC_DIR):
    dirs[:] = [d for d in dirs if not d.startswith(".")]
    audio = {}
    for fname in files:
        ext = os.path.splitext(fname)[1].lower()
        if ext in AUDIO_EXTS:
            stem = os.path.splitext(fname)[0]
            audio.setdefault(stem, []).append((ext, os.path.join(root, fname)))

    for stem, candidates in audio.items():
        exempt = set()
        new_candidates = []
        for ext, path in candidates:
            if is_lossless(ext, path):
                short = path.replace(MUSIC_DIR + "/", "")[-70:]
                mp3_path = convert_flac_to_mp3(path)
                if mp3_path == "EXISTS":
                    print(f"  Skip convert, mp3 exists: {short}")
                    skipped_convert += 1
                    new_candidates.append((ext, path))
                elif mp3_path:
                    synced = flush_to_disk(mp3_path)
                    ok, why = transcode_is_sound(path, mp3_path)
                    if ok and not synced:
                        ok, why = False, "could not fsync output to disk"
                    if not ok:
                        print(f"  VERIFY FAILED ({why}), keeping flac: {short}")
                        if os.path.exists(mp3_path):
                            rm(mp3_path)
                        errors += 1
                        new_candidates.append((ext, path))
                        exempt.add(path)
                        continue
                    print(f"  Converted: {short}")
                    rm(path)
                    new_candidates.append((".mp3", mp3_path))
                    exempt.add(mp3_path)
                    converted += 1
                else:
                    errors += 1
                    new_candidates.append((ext, path))  # keep on error
                    exempt.add(path)
            else:
                new_candidates.append((ext, path))

        best_path = None
        best_bitrate = 0
        skipped_probe = 0
        kept_exempt = [p for _, p in new_candidates if p in exempt]
        for ext, path in new_candidates:
            if path in exempt:
                continue
            _, bitrate = get_audio_info(path)
            if bitrate is None:
                skipped_probe += 1
                errors += 1
                continue
            if bitrate >= MIN_BITRATE:
                if bitrate > best_bitrate:
                    if best_path:
                        rm(best_path)
                        deleted += 1
                    best_path = path
                    best_bitrate = bitrate
                else:
                    rm(path)
                    deleted += 1
            else:
                short = path.replace(MUSIC_DIR + "/", "")[-70:]
                try:
                    quarantine(path)
                    print(f"  Quarantined [{bitrate//1000}k]: {short}")
                    quarantined += 1
                except OSError as e:
                    print(f"  Quarantine failed {short}: {e}")
                    errors += 1

        if best_path or kept_exempt:
            kept += 1

print(f"\n--- Done ---")
print(f"Converted (FLAC→MP3): {converted}")
print(f"Skipped convert (mp3 existed): {skipped_convert}")
print(f"Deleted (duplicates): {deleted}")
print(f"Quarantined (<320):   {quarantined}  -> {QUARANTINE}")
print(f"Kept (320k MP3):      {kept}")
if errors:
    print(f"Errors:               {errors}")

if not LIDARR_KEY:
    print("WARNING: LIDARR_API_KEY not set — skipping rescan")
    sys.exit(0)

req = urllib.request.Request(
    f"{LIDARR_BASE}/api/v1/command",
    data=json.dumps({"name": "RescanFolders"}).encode(),
    headers={"X-Api-Key": LIDARR_KEY, "Content-Type": "application/json"},
    method="POST"
)
try:
    urllib.request.urlopen(req, timeout=10)
    print("Triggered Lidarr library rescan.")
except Exception as e:
    print(f"Lidarr rescan trigger failed: {e}")
