"""Rename audio files to "NN - Title.ext" from their tags, in place.

WHY NOT LIDARR'S RenameArtist

Lidarr renames from its own track-to-album mapping, and that mapping is
demonstrably wrong here: a prior rename would have moved Grateful Dead files
into a Prince folder, because two artists' files sat under one album id. Its
rename also MOVES files between directories, so a bad mapping does not produce
a bad name, it produces a file in another artist's folder. 20,320 of 81,197
trackfiles are orphaned, and the cull and tag repair have made the database
staler still.

This reads the tags on the file itself and renames WITHIN the directory. A
wrong tag yields a wrong name in the right folder, which is visible and
trivially reversible. It cannot relocate anything.

WHY FILENAMES MATTER WHEN THE DATABASE IS BUILT FROM TAGS

Rockbox's Files view browses the directory tree, and that is how this library
is actually navigated. The Database view is tags. Both have to be right, and
they are fixed by different means: tags by the split proposals, names by this.

REFUSALS

Every one of these leaves the file alone rather than guessing:
  - no title tag, or no track number
  - the computed name collides with a different existing file
  - the name is already correct
A rename is skipped, never forced, because two files fighting over one name
loses one of them and this library holds the only copy of some content.

REVERSAL

--apply writes an undo log of "old\tnew" per rename. The ZFS snapshot cannot
serve here: rolling back to it would also discard the tag repair that this
library now depends on. The log is the only way to undo the names alone.

USAGE
    normalize-filenames.py [library_root] [--apply] [--artist NAME]
"""
import os
import re
import sys

from mutagen import File as MutagenFile
from mutagen.id3 import ID3

LIB = "/storage/services/lidarr/music"
UNDO = "/storage/tmp/filename-undo.tsv"
COLLIDE = "/storage/tmp/filename-collisions.tsv"
AUDIO = (".mp3", ".flac", ".m4a", ".ogg", ".opus")

_VFAT_MAP = {
    '"': "'",
    "*": "",
    "/": "+",
    ":": " -",
    "<": "",
    ">": "",
    "?": "",
    "\\": "",
    "|": "-",
}
_VFAT_BAD = str.maketrans(_VFAT_MAP)

TITLE = ("TIT2", "title", "\xa9nam")
TRACK = ("TRCK", "tracknumber", "trkn")

def vfat_safe(name):
    name = name.translate(_VFAT_BAD)
    name = "".join(ch for ch in name if ord(ch) >= 32)
    name = re.sub(r"\s{2,}", " ", name)
    return name.rstrip(". ") or "untitled"

def val(tags, keys):
    for k in keys:
        try:
            v = tags.get(k)
        except Exception:
            continue
        if v is None:
            continue
        if isinstance(v, list):
            v = v[0] if v else None
        s = str(v).strip()
        if s:
            return s
    return ""

def tracknum(s):
    """First integer of "7", "7/12" or "07". Returns None if there is none."""
    m = re.match(r"\s*(\d+)", s or "")
    if not m:
        return None
    n = int(m.group(1))
    return n if 0 < n < 1000 else None

def read_tags(p):
    if p.lower().endswith(".mp3"):
        try:
            return ID3(p)
        except Exception:
            return {}
    m = MutagenFile(p)
    return (m.tags or {}) if m is not None else {}

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else LIB
    apply = "--apply" in sys.argv
    only = None
    if "--artist" in sys.argv:
        only = sys.argv[sys.argv.index("--artist") + 1]

    renamed = already = notag = collide = failed = 0
    samples = []
    undo = open(UNDO, "a") if apply else None
    col = open(COLLIDE, "w")
    for dirpath, dirs, files in os.walk(root):
        if os.path.normpath(dirpath) == os.path.normpath(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            if only:
                dirs[:] = [d for d in dirs if d == only]
        for f in sorted(files):
            if not f.lower().endswith(AUDIO):
                continue
            p = os.path.join(dirpath, f)
            ext = os.path.splitext(f)[1].lower()
            try:
                tags = read_tags(p)
            except Exception:
                failed += 1
                continue
            title = val(tags, TITLE)
            num = tracknum(val(tags, TRACK))
            if not title or num is None:
                notag += 1
                continue
            want = vfat_safe(f"{num:02d} - {title}") + ext
            if want == f:
                already += 1
                continue
            target = os.path.join(dirpath, want)
            if os.path.exists(target) and os.path.normcase(
                    os.path.abspath(target)) != os.path.normcase(
                    os.path.abspath(p)):
                collide += 1
                col.write(f"{p}\t{target}\t{os.path.getsize(p)}\t"
                          f"{os.path.getsize(target)}\n")
                col.flush()
                continue
            if apply:
                try:
                    os.rename(p, target)
                except OSError:
                    failed += 1
                    continue
                undo.write(f"{p}\t{target}\n")
                undo.flush()
            renamed += 1
            if len(samples) < 12:
                samples.append((f, want))

    col.close()
    if undo:
        undo.close()
    verb = "renamed" if apply else "would rename"
    print(f"{verb:14}: {renamed:,}")
    print(f"already correct: {already:,}")
    print(f"no usable tag  : {notag:,}   (left alone, never guessed)")
    print(f"name collision : {collide:,}   (left alone, would lose a file)")
    print(f"                 listed in {COLLIDE}")
    print(f"failed         : {failed:,}")
    print()
    for a, b in samples:
        print(f"  {a[:56]}\n    -> {b[:56]}")
    if apply:
        print(f"\nundo log: {UNDO}")
    else:
        print("\nDRY RUN — pass --apply to rename")

if __name__ == "__main__":
    main()
