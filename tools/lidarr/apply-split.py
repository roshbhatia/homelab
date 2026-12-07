"""Write the corrected album/date/track tags from an approved split proposal.

WHY TAGS ONLY, AND NOT MOVING FILES

Rockbox browses its Database by TAG. Correcting album, date and track number is
therefore sufficient to un-merge the albums on the device — the folder can stay
untidy and nothing on screen will show it. Moving files would additionally break
every Lidarr TrackFile path, and stale rows pointing at missing files are exactly
what aborts a Lidarr rescan partway. Folder layout can be fixed later, by Lidarr
itself, once the tags it would rename from are correct.

WHAT THIS DELIBERATELY DOES NOT DO

It does not touch the audio, the title, or the artist. It writes the four fields
that decide which album a track belongs to, and nothing else. The original title
is the evidence that produced the match; overwriting it would destroy the ability
to re-check this later.

SAFETY

  - `storage/services@pre-metadata-repair` must exist. One `zfs rollback` undoes
    everything this writes.
  - Each file is verified after the write: bytes must still be within 50% of what
    the declared bitrate and duration imply. A duration check alone CANNOT detect
    a truncated file — measured on this library, a 257s file cut to a third of its
    bytes still reported 257s.
  - --apply is required. Without it this prints what it would do and exits.

USAGE
    apply-split.py <proposal.json> [--apply]
"""
import json
import os
import sys

from mutagen import File as MutagenFile
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

LIB = "/storage/services/lidarr/music"

def verify(path):
    """True if the file still looks whole after writing."""
    try:
        m = MutagenFile(path)
        br = getattr(getattr(m, "info", None), "bitrate", 0) or 0
        dur = getattr(getattr(m, "info", None), "length", 0) or 0
        if not br or not dur:
            return True
        implied = (br / 8.0) * dur
        return os.path.getsize(path) >= implied * 0.5
    except Exception:
        return False

def main():
    proposal = json.load(open(sys.argv[1]))
    apply = "--apply" in sys.argv
    artist = proposal["artist"]
    folder = os.path.join(LIB, artist, proposal["folder"])

    plan = []
    for key, items in proposal["assign"].items():
        album, date = key.rsplit("|", 1)
        for pos, fname in items:
            plan.append((os.path.join(folder, fname), album, date, pos))

    print(f"{len(plan)} files across {len(proposal['assign'])} releases")
    if proposal.get("unmatched"):
        print(f"{len(proposal['unmatched'])} unmatched files will NOT be touched")

    if not apply:
        for p, album, date, pos in sorted(plan, key=lambda x: (x[1], x[3])):
            print(f"  {date}  {album[:34]:36} #{pos:<3} {os.path.basename(p)[:40]}")
        print("\nDRY RUN — pass --apply to write")
        return

    ok = failed = 0
    for p, album, date, pos in plan:
        if not os.path.exists(p):
            print(f"  missing: {p}")
            failed += 1
            continue
        before = os.path.getsize(p)
        try:
            try:
                tags = EasyID3(p)
            except Exception:
                mp3 = MP3(p)
                mp3.add_tags()
                mp3.save()
                tags = EasyID3(p)
            tags["album"] = album
            tags["date"] = date
            tags["tracknumber"] = str(pos)
            tags["albumartist"] = artist
            tags.save()
        except Exception as e:
            print(f"  write failed {os.path.basename(p)}: {e}")
            failed += 1
            continue
        if not verify(p):
            print(f"  VERIFY FAILED (possible truncation) {p} "
                  f"{before} -> {os.path.getsize(p)}")
            failed += 1
            continue
        ok += 1

    print(f"\nwritten {ok}, failed {failed}")
    if failed:
        print("rollback: sudo zfs rollback storage/services@pre-metadata-repair")

if __name__ == "__main__":
    main()
