"""Resolve two files in one folder that claim the same "NN - Title" name.

WHERE THE INPUT COMES FROM

normalize-filenames.py refuses to rename a file onto an existing one and logs
the pair instead. A collision means both files carry the SAME track number and
the SAME title inside the SAME album folder — the signature of a reissue
stacked on the original, e.g. Velocity Girl's "Copacetic" holding every track
twice, once as "0101 Pretty Sister.mp3" and once as "01 - Pretty Sister.mp3".

WHY BYTE COMPARISON IS NOT THE TEST

The obvious check — do the audio payloads match — answers the wrong question.
Two 320 kbps CBR files of a 299.2-second track are both exactly 11,970,350
bytes no matter which encoder produced them, so equal length proves nothing,
and unequal bytes only means "a different rip", not "a different song". Every
Velocity Girl "Copacetic" duplicate is byte-different and still plainly the
same track twice.

WHAT ACTUALLY DISCRIMINATES

Duration. A collision already establishes same folder, same track number, same
title, which is far stronger evidence than title alone. What remains to rule
out is a genuinely different performance — a live take or alternate cut that
happens to share a title and slot. Those differ in length; a redundant rip does
not.

  duration within 5s   the same song twice. Cull the loser, keep the file
                       holding the canonical name, preferring the larger audio
                       payload when they differ.
  duration differs     KEEP BOTH and report. A live take is not a duplicate.
  duration unknown     KEEP BOTH. Never cull on missing evidence.

WHERE THE 5 SECONDS COMES FROM

Measured, not chosen. Across all 3,952 collisions in this library the deltas
are sharply bimodal: 92.5% under 0.5s, 2.9% at 0.5-2s, 2.8% at 2-5s, then a
fourfold cliff to 0.7% at 5-10s and 1.8% above 5s in total. An initial 2s
tolerance cut straight through a real cluster — one album's tracks all differed
by exactly 2s, which is one rip carrying a uniform extra lead-in, not six live
takes. Re-measure before changing this; a different library will have a
different knee.

Culled files are MOVED to a holding directory, never deleted. This library is
the only copy of some content.

USAGE
    dedupe-collisions.py <collisions.tsv> [--apply]
"""
import os
import shutil
import sys

from mutagen.id3 import ID3
from mutagen.mp3 import MP3

CULL = "/storage/services/.cull/dupes"
TOLERANCE = 5.0

def audio_offset(path):
    """Byte offset where the audio starts, i.e. just past the ID3v2 block.

    A missing or unreadable tag means offset 0, which is correct for a file with
    no ID3v2 header at all.
    """
    try:
        return ID3(path).size
    except Exception:
        return 0

def audio_len(path):
    n = os.path.getsize(path) - audio_offset(path)
    try:
        with open(path, "rb") as fh:
            fh.seek(-128, os.SEEK_END)
            if fh.read(3) == b"TAG":
                n -= 128
    except Exception:
        pass
    return n

def duration(path):
    """Seconds, or None when it cannot be established cheaply.

    For CBR — which is nearly everything here after the 320 kbps transcode —
    mutagen derives length from the file size and needs no scan. Returning None
    rather than a guess matters: a wrong duration here culls a real recording.
    """
    try:
        return float(MP3(path).info.length) or None
    except Exception:
        return None

def same_song(a, b):
    """(verdict, reason) for two files that already collide on number+title."""
    da, db = duration(a), duration(b)
    if da is None or db is None:
        return False, "duration unknown"
    if abs(da - db) > TOLERANCE:
        return False, f"{da:.0f}s vs {db:.0f}s"
    return True, f"{da:.0f}s"

def disc_of(path):
    try:
        v = ID3(path).get("TPOS")
        return str(v).split("/")[0].strip() if v else ""
    except Exception:
        return ""

def main():
    log = sys.argv[1]
    apply = "--apply" in sys.argv
    dup = diff = gone = unknown = 0
    kept_examples = []
    freed = 0

    for line in open(log):
        parts = line.rstrip("\n").split("\t")
        if len(parts) != 4:
            continue
        src, dst = parts[0], parts[1]
        if not (os.path.exists(src) and os.path.exists(dst)):
            gone += 1
            continue
        ok, why = same_song(src, dst)
        if not ok:
            if why == "duration unknown":
                unknown += 1
            else:
                diff += 1
                if len(kept_examples) < 10:
                    kept_examples.append((os.path.basename(src), why))
            continue
        dup += 1
        loser = src if audio_len(src) <= audio_len(dst) else dst
        freed += os.path.getsize(loser)
        if apply:
            rel = os.path.relpath(loser, "/storage/services/lidarr/music")
            out = os.path.join(CULL, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            try:
                shutil.move(loser, out)
            except Exception:
                gone += 1

    verb = "culled" if apply else "would cull"
    print(f"{verb} as the same song   : {dup:,}")
    print(f"different length, KEPT    : {diff:,}")
    print(f"duration unknown, KEPT    : {unknown:,}")
    print(f"already resolved/missing  : {gone:,}")
    print(f"space reclaimed           : {freed / 2**30:.1f} GiB")
    if kept_examples:
        print("\ndifferent length — a live or alternate take, left alone:")
        for name, why in kept_examples:
            print(f"  {name[:52]:54} {why}")
    if apply:
        print(f"\nculled files moved to {CULL}")
    else:
        print("\nDRY RUN — pass --apply to cull")

if __name__ == "__main__":
    main()
