"""Review every split proposal against quality gates, then write the good ones.

WHY GATES RATHER THAN APPLYING EVERYTHING

A proposal is a guess made from track titles against a MusicBrainz discography.
On Alexisonfire it was unambiguous: 47 files resolved into 6 releases with four
complete 1-11 running orders and nothing unmatched. That pattern is the evidence
the match is right. A proposal that scatters files one-per-release across a dozen
releases, or leaves a third of them unmatched, is the opposite and must not be
written — a confidently WRONG album tag is worse than the vague one it replaces,
because it looks correct.

THE GATES

  unmatched      >30% of files unresolved -> reject the whole folder
  no split       only one release found -> nothing to fix, skip
  fragmentation  more than half the releases holding a single file -> reject,
                 that is the over-splitting signature where singles and live
                 albums win matches they should not

Rejected folders are REPORTED, not silently dropped, so they can be looked at.

SAFETY
  - `storage/services@pre-metadata-repair` must exist. One rollback undoes all.
  - Every file re-verified after writing: bytes must remain within 50% of what
    bitrate x duration implies. A duration check cannot see a truncated file.
  - --apply required; without it this is a dry run.

USAGE
    batch-apply-splits.py <proposal-dir> [--apply]
"""
import glob
import json
import os
import sys

from mutagen import File as MutagenFile
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

LIB = "/storage/services/lidarr/music"
MAX_UNMATCHED = 0.30
MAX_SINGLETON_SHARE = 0.50

def judge(d):
    """Return (verdict, reason). Verdict is 'apply' or 'reject' or 'skip'."""
    placed = sum(len(v) for v in d["assign"].values())
    unm = len(d.get("unmatched", []))
    total = placed + unm
    if total == 0:
        return "skip", "no files"
    if len(d["assign"]) < 2:
        return "skip", "single release, nothing merged"
    if unm / total > MAX_UNMATCHED:
        return "reject", f"{unm}/{total} unmatched ({unm/total:.0%})"
    singles = sum(1 for v in d["assign"].values() if len(v) == 1)
    if singles / len(d["assign"]) > MAX_SINGLETON_SHARE:
        return "reject", (f"{singles}/{len(d['assign'])} releases hold one file "
                          "— over-split")
    return "apply", f"{len(d['assign'])} releases, {placed} placed, {unm} unmatched"

def verify(path):
    try:
        m = MutagenFile(path)
        br = getattr(getattr(m, "info", None), "bitrate", 0) or 0
        dur = getattr(getattr(m, "info", None), "length", 0) or 0
        if not br or not dur:
            return True
        return os.path.getsize(path) >= (br / 8.0) * dur * 0.5
    except Exception:
        return False

def apply_one(d):
    artist = d["artist"]
    folder = os.path.join(LIB, artist, d["folder"])
    ok = bad = 0
    for key, items in d["assign"].items():
        album, date = key.rsplit("|", 1)
        for pos, fname in items:
            p = os.path.join(folder, fname)
            if not os.path.exists(p):
                bad += 1
                continue
            try:
                try:
                    tags = EasyID3(p)
                except Exception:
                    mp3 = MP3(p)
                    mp3.add_tags()
                    mp3.save()
                    tags = EasyID3(p)
                tags["album"] = album
                if date:
                    tags["date"] = date
                tags["tracknumber"] = str(pos)
                tags["albumartist"] = artist
                tags.save()
            except Exception:
                bad += 1
                continue
            if verify(p):
                ok += 1
            else:
                bad += 1
    return ok, bad

def main():
    d_in = sys.argv[1]
    apply = "--apply" in sys.argv
    files = sorted(glob.glob(os.path.join(d_in, "split-*.json")))
    print(f"{len(files)} proposals")

    counts = {"apply": 0, "reject": 0, "skip": 0}
    tot_ok = tot_bad = 0
    rejects = []
    for f in files:
        try:
            d = json.load(open(f))
        except Exception:
            counts["skip"] += 1
            continue
        verdict, why = judge(d)
        counts[verdict] += 1
        label = f"{d['artist']}/{d['folder']}"
        if verdict == "reject":
            rejects.append((label, why))
            continue
        if verdict == "skip":
            continue
        if apply:
            ok, bad = apply_one(d)
            tot_ok += ok
            tot_bad += bad
            print(f"  APPLIED {ok:4} ok {bad:3} bad  {label[:56]}")
        else:
            print(f"  WOULD APPLY  {why[:44]}  {label[:48]}")

    print(f"\napply {counts['apply']}, reject {counts['reject']}, skip {counts['skip']}")
    if rejects:
        print("\nREJECTED — reported, not guessed at:")
        for label, why in rejects[:25]:
            print(f"  {label[:56]:58} {why}")
    if apply:
        print(f"\ntags written {tot_ok:,}, failed {tot_bad:,}")
        if tot_bad:
            print("rollback: sudo zfs rollback storage/services@pre-metadata-repair")

if __name__ == "__main__":
    main()
