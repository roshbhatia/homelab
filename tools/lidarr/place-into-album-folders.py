"""Move a split folder's files into one directory per album, from its proposal.

WHY THIS EXISTS SEPARATELY FROM THE TAG SPLIT

Correcting tags un-merges albums in Rockbox's DATABASE view. It changes nothing
in the FILES view, which browses the directory tree — so after the split,
Built To Spill's three albums carry the right tags and still sit in one folder
called "Ancient Melodies Of The Future". The Files view is how this library is
actually navigated, so the tag fix alone does not solve the reported problem.

WHY IT IS DRIVEN BY THE PROPOSAL AND NOT BY THE TAGS ON DISK

The proposals that were APPLIED passed the gates in batch-apply-splits.py:
under 30% unmatched, no over-splitting. Re-reading tags off disk would also pick
up the 55 folders whose proposals were REJECTED, whose album tags are still the
vague dumping-ground value, and scatter them on a guess the gates already
refused. Only evidence that survived the gates is acted on.

WHY MOVES NEVER LEAVE THE ARTIST DIRECTORY

Lidarr's own rename moves across artists, and on this library it would have put
Grateful Dead files into a Prince folder. Every move here is from
"<artist>/<dump>/file" to "<artist>/<album>/file". A wrong album tag misfiles a
track one directory sideways, in plain view, and reversibly. It cannot lose a
track into another artist.

REFUSALS
  - unmatched files are NOT moved; they stay in the original folder
  - a move whose destination already exists is skipped, never overwritten
  - the source folder is removed only when it ends up empty

USAGE
    place-into-album-folders.py <proposal-dir> [--apply]
"""
import glob
import json
import os
import sys

LIB = "/storage/services/lidarr/music"
MAX_UNMATCHED = 0.30
MAX_SINGLETON_SHARE = 0.50

_VFAT_BAD = str.maketrans({c: "_" for c in '"*/:<>?\\|'})

def vfat_safe(name):
    name = name.translate(_VFAT_BAD)
    name = "".join(ch for ch in name if ord(ch) >= 32)
    return name.rstrip(". ") or "untitled"

def accepted(d):
    """The SAME gates batch-apply-splits.py used, so the two never disagree.

    If this moved files for a proposal whose tags were never written, the folder
    would say one album and the tags another — worse than either error alone.
    """
    placed = sum(len(v) for v in d["assign"].values())
    unm = len(d.get("unmatched", []))
    total = placed + unm
    if total == 0 or len(d["assign"]) < 2:
        return False
    if unm / total > MAX_UNMATCHED:
        return False
    singles = sum(1 for v in d["assign"].values() if len(v) == 1)
    return singles / len(d["assign"]) <= MAX_SINGLETON_SHARE

def main():
    d_in = sys.argv[1]
    apply = "--apply" in sys.argv
    moved = skipped = exists = folders = 0
    samples = []

    for f in sorted(glob.glob(os.path.join(d_in, "split-*.json"))):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if not accepted(d):
            continue
        artist_dir = os.path.join(LIB, d["artist"])
        src_dir = os.path.join(artist_dir, d["folder"])
        if not os.path.isdir(src_dir):
            continue
        folders += 1
        for key, items in d["assign"].items():
            album = key.rsplit("|", 1)[0]
            dst_dir = os.path.join(artist_dir, vfat_safe(album))
            for _pos, fname in items:
                src = os.path.join(src_dir, fname)
                if not os.path.exists(src):
                    skipped += 1
                    continue
                if os.path.abspath(src_dir) == os.path.abspath(dst_dir):
                    skipped += 1
                    continue
                dst = os.path.join(dst_dir, fname)
                if os.path.exists(dst):
                    exists += 1
                    continue
                if apply:
                    os.makedirs(dst_dir, exist_ok=True)
                    try:
                        os.rename(src, dst)
                    except OSError:
                        skipped += 1
                        continue
                moved += 1
                if len(samples) < 10:
                    samples.append((d["artist"], d["folder"], vfat_safe(album)))
        if apply:
            try:
                os.rmdir(src_dir)
            except OSError:
                pass

    verb = "moved" if apply else "would move"
    print(f"{verb:12}: {moved:,} files across {folders} split folders")
    print(f"skipped     : {skipped:,}")
    print(f"dst existed : {exists:,}   (never overwritten)")
    print()
    for artist, src, dst in samples:
        print(f"  {artist[:24]}/{src[:26]}  ->  {dst[:34]}")
    if not apply:
        print("\nDRY RUN — pass --apply to move")

if __name__ == "__main__":
    main()
