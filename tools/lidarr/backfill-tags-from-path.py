"""Write missing title/track/album/artist tags from the file's own path.

WHY THESE FILES NEED IT

408 files carry no title and no track number, and 362 of those carry no album
or artist either. Rockbox builds its Database from TAGS, so every one of them is
invisible under Artist and Album browsing — they exist only in the Files view.
normalize-filenames.py correctly refused to touch them, because it renames FROM
tags and there was nothing to rename from.

WHY THE PATH IS TRUSTWORTHY HERE

It is not a guess. These files are already named "NN - Title.ext" as they
arrived — "01 - Teen Age Riot (Album Version).mp3" states its track number and
its title. The library layout is "<artist>/<album>/<file>", which is what the
Files view has been browsed by all along, so the two directory levels give
artist and album directly.

This is the exact inverse of normalize-filenames.py, and the two must never run
against the same file for the same field: that one derives names from tags, this
one derives tags from names. It therefore writes ONLY fields that are missing,
and never overwrites a tag that already holds a value.

WHAT IT REFUSES

  - a filename that does not parse as "NN - Title" or "NN Title"
  - any field that already has a value
  - a title that would come out empty after stripping the number

USAGE
    backfill-tags-from-path.py [library_root] [--apply]
"""
import os
import re
import sys

from mutagen.id3 import ID3, TALB, TIT2, TPE1, TPE2, TRCK

LIB = "/storage/services/lidarr/music"
AUDIO = (".mp3",)
NAME = re.compile(r"^\s*(\d{1,3})\s*[-._]?\s+(.+)$")

UNSANITISE = ((" - ", ": "),)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else LIB
    apply = "--apply" in sys.argv

    wrote = skipped = unparsed = failed = 0
    fields = {"title": 0, "track": 0, "album": 0, "artist": 0}
    samples = []

    for dirpath, dirs, files in os.walk(root):
        if os.path.normpath(dirpath) == os.path.normpath(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
        rel = os.path.relpath(dirpath, root).split(os.sep)
        if len(rel) < 2 or rel[0] == ".":
            continue
        artist_dir, album_dir = rel[0], rel[1]
        for f in sorted(files):
            if not f.lower().endswith(AUDIO):
                continue
            p = os.path.join(dirpath, f)
            try:
                tags = ID3(p)
            except Exception:
                try:
                    tags = ID3()
                except Exception:
                    failed += 1
                    continue

            def has(frame):
                v = tags.get(frame)
                return bool(v and str(v).strip())

            need = [k for k, fr in (("title", "TIT2"), ("track", "TRCK"),
                                    ("album", "TALB"), ("artist", "TPE1"))
                    if not has(fr)]
            if not need:
                skipped += 1
                continue

            m = NAME.match(os.path.splitext(f)[0])
            if not m and ("title" in need or "track" in need):
                unparsed += 1
                continue

            changed = []
            if m:
                num, title = m.group(1), m.group(2).strip()
                for a, b in UNSANITISE:
                    title = title.replace(a, b)
                if "title" in need and title:
                    tags.add(TIT2(encoding=3, text=title))
                    changed.append("title")
                if "track" in need:
                    tags.add(TRCK(encoding=3, text=str(int(num))))
                    changed.append("track")
            if "album" in need:
                tags.add(TALB(encoding=3, text=album_dir))
                changed.append("album")
            if "artist" in need:
                tags.add(TPE1(encoding=3, text=artist_dir))
                if not has("TPE2"):
                    tags.add(TPE2(encoding=3, text=artist_dir))
                changed.append("artist")
            if not changed:
                skipped += 1
                continue

            if apply:
                try:
                    tags.save(p)
                except Exception:
                    failed += 1
                    continue
            for c in changed:
                fields[c] += 1
            wrote += 1
            if len(samples) < 10:
                samples.append((f, ",".join(changed)))

    verb = "tagged" if apply else "would tag"
    print(f"{verb:14}: {wrote:,} files")
    for k, n in fields.items():
        print(f"  {k:8}: {n:,}")
    print(f"already tagged: {skipped:,}")
    print(f"unparsable name: {unparsed:,}   (left alone, never guessed)")
    print(f"failed        : {failed:,}")
    print()
    for f, c in samples:
        print(f"  {f[:58]:60} <- {c}")
    if not apply:
        print("\nDRY RUN — pass --apply to write tags")

if __name__ == "__main__":
    main()
