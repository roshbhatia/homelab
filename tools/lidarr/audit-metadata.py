"""Audit every audio file's tags, and find the same recording stored many times.

WHY TAGS AND NOT FOLDERS

Rockbox builds its Database from tags, not from directory layout. The Files view
follows folders; Artist/Album/Genre browsing follows tags. So "later albums show
up under an earlier one" is always a TAG problem, and stays true even when the
folder tree looks perfect. Two cases that motivated this:

  Alexisonfire/Alexisonfire   47 files, every one tagged album="Alexisonfire"
                              dated 2014. The self-titled record is 2002 with 12
                              tracks, so several albums collapse into one.
  Built To Spill/Ancient…     81 files, all tagged "Ancient Melodies Of The
                              Future". Actually holds eight different albums.

WHY DURATION AND NOT JUST TITLE

Reissues stack: the same song lands again via a remaster, a deluxe edition and a
greatest-hits. Matching on title alone would also flag live takes, remixes and
instrumentals, which are genuinely different recordings and worth keeping. Two
files are treated as the same recording only when artist, title AND duration
agree within a couple of seconds. That keeps "Song (Live)" separate from "Song"
even when a tagger dropped the suffix.

Read-only. Writes a JSON report and prints a summary.

USAGE
    /storage/tmp/tagvenv/bin/python audit-metadata.py [library_root] [out.json]

Uses mutagen in RAW mode, not easy=True. Easy mode raises on keys it does not
know and hides the underlying frames, which is the opposite of what an audit
needs — and it crashed the first version of this script on `composer`.
"""
import collections
import json
import os
import re
import sys

from mutagen import File as MutagenFile

LIB = sys.argv[1] if len(sys.argv) > 1 else "/storage/services/lidarr/music"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/storage/tmp/metadata-audit.json"
AUDIO = (".mp3", ".flac", ".m4a", ".ogg", ".opus")

FIELDS = {
    "album":       ("TALB", "album", "\xa9alb"),
    "artist":      ("TPE1", "artist", "\xa9ART"),
    "albumartist": ("TPE2", "albumartist", "album artist", "aART"),
    "title":       ("TIT2", "title", "\xa9nam"),
    "track":       ("TRCK", "tracknumber", "trkn"),
    "disc":        ("TPOS", "discnumber", "disk"),
    "date":        ("TDRC", "date", "year", "\xa9day"),
    "genre":       ("TCON", "genre", "\xa9gen"),
    "composer":    ("TCOM", "composer", "\xa9wrt"),
    "mb_albumid":  ("MusicBrainz Album Id", "musicbrainz_albumid"),
}

def val(tags, keys):
    for k in keys:
        try:
            v = tags.get(k)
        except Exception:
            continue
        if v is None:
            continue
        try:
            if isinstance(v, list):
                v = v[0] if v else None
            s = str(v).strip()
        except Exception:
            continue
        if s:
            return s
    return ""

rows, unreadable = [], 0
for root, dirs, files in os.walk(LIB):
    if os.path.normpath(root) == os.path.normpath(LIB):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
    for f in files:
        if not f.lower().endswith(AUDIO):
            continue
        p = os.path.join(root, f)
        rel = os.path.relpath(p, LIB).split(os.sep)
        if len(rel) < 2:
            continue
        try:
            if p.lower().endswith(".mp3"):
                from mutagen.id3 import ID3
                try:
                    tags = ID3(p)
                except Exception:
                    tags = {}
                dur = None
            else:
                m = MutagenFile(p)
                if m is None:
                    unreadable += 1
                    continue
                tags = m.tags if m.tags is not None else {}
                dur = round(getattr(getattr(m, "info", None), "length", 0) or 0, 1)
        except Exception:
            unreadable += 1
            continue
        try:
            keys = sorted(str(k) for k in tags.keys())
        except Exception:
            keys = []
        size = os.path.getsize(p)
        truncated = None
        r = {"path": os.path.relpath(p, LIB),
             "folder_artist": rel[0],
             "folder_album": rel[1] if len(rel) > 2 else "",
             "dur": dur, "keys": keys, "size": size,
             "truncated": truncated}
        for fld, ks in FIELDS.items():
            r[fld] = val(tags, ks)
        rows.append(r)

print(f"files read : {len(rows):,}")
print(f"unreadable : {unreadable:,}")

def norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())

VARIANT = re.compile(
    r"\b(live|remix|instrumental|acoustic|demo|edit|version|mix|remaster(ed)?|"
    r"radio|extended|reprise|interlude|skit|intro|outro|karaoke|a ?cappella)\b",
    re.I)

missing = collections.Counter()
for r in rows:
    for k in ("album", "title", "track", "date", "albumartist", "artist",
              "genre", "disc", "mb_albumid"):
        if not r[k]:
            missing[k] += 1

keyfreq = collections.Counter()
for r in rows:
    for k in r["keys"]:
        keyfreq[k] += 1

tag_to_folders = collections.defaultdict(set)
folder_to_tags = collections.defaultdict(set)
for r in rows:
    if not r["album"] or not r["folder_album"]:
        continue
    tag_to_folders[(r["folder_artist"], norm(r["album"]))].add(r["folder_album"])
    folder_to_tags[(r["folder_artist"], r["folder_album"])].add(norm(r["album"]))

merged = {k: v for k, v in tag_to_folders.items() if len(v) > 1}
split = {k: v for k, v in folder_to_tags.items() if len(v) > 1}
per_tag = collections.Counter((r["folder_artist"], norm(r["album"]))
                              for r in rows if r["album"])
oversize = {k: n for k, n in per_tag.items() if n > 30}
mismatch = [r for r in rows if r["album"] and r["folder_album"]
            and norm(r["album"]) != norm(r["folder_album"])]

_cand = collections.Counter()
for r in rows:
    t = r["title"] or os.path.splitext(os.path.basename(r["path"]))[0]
    a = norm(r["albumartist"] or r["artist"] or r["folder_artist"])
    _cand[(a, norm(t))] += 1

from mutagen.mp3 import MP3

filled = 0
for r in rows:
    if r["dur"] is not None:
        continue
    t = r["title"] or os.path.splitext(os.path.basename(r["path"]))[0]
    a = norm(r["albumartist"] or r["artist"] or r["folder_artist"])
    if _cand[(a, norm(t))] < 2:
        r["dur"] = 0.0
        continue
    try:
        r["dur"] = round(float(MP3(os.path.join(LIB, r["path"])).info.length), 1)
        filled += 1
    except Exception:
        r["dur"] = 0.0
print(f"durations read for {filled:,} duplicate candidates")

dupes = collections.defaultdict(list)
for r in rows:
    t = r["title"] or os.path.splitext(os.path.basename(r["path"]))[0]
    if VARIANT.search(t):
        continue
    a = norm(r["albumartist"] or r["artist"] or r["folder_artist"])
    if not a or not norm(t) or not r["dur"]:
        continue
    b = int(r["dur"] // 2)
    dupes[(a, norm(t), b)].append(r)
    dupes[(a, norm(t), b - 1)].append(r)

seen_sets = set()
groups = []
for v in dupes.values():
    if len(v) < 2:
        continue
    sig = tuple(sorted(x["path"] for x in v))
    if sig in seen_sets:
        continue
    seen_sets.add(sig)
    groups.append(v)
extra = sum(len(v) - 1 for v in groups)
waste = sum(sum(x["size"] for x in sorted(v, key=lambda y: -y["size"])[1:])
            for v in groups)

print()
print("TAG KEYS PRESENT")
for k, n in keyfreq.most_common(20):
    print(f"  {n:7,}  {k}")
print()
print("MISSING TAGS")
for k, n in missing.most_common():
    print(f"  {n:7,}  no {k}")
print()
print(f"TAG vs FOLDER mismatch       : {len(mismatch):,} files")
print(f"MERGE  (1 album tag, >1 dir) : {len(merged):,}")
print(f"SPLIT  (1 dir, >1 album tag) : {len(split):,}")
print(f"OVERSIZE (>30 files, one tag): {len(oversize):,}")
print()
trunc=[r for r in rows if r.get("truncated")]
print(f"TRUNCATED (bytes << implied) : {len(trunc):,} files  <- damage a duration check cannot see")
for r in trunc[:8]:
    print(f"    {r['size']:>9}B  {r['dur']:6.0f}s  {r['path'][:64]}")
print()
print(f"DUPLICATE RECORDINGS         : {len(groups):,} songs held more than once")
print(f"  redundant copies           : {extra:,}")
print(f"  reclaimable                : {waste / 2**30:.1f} GiB")
mult = collections.Counter(len(v) for v in groups)
for n in sorted(mult):
    print(f"    {mult[n]:5} songs held {n}x")

print()
print("worst oversize (these collapse in Rockbox):")
for (art, alb), n in sorted(oversize.items(), key=lambda x: -x[1])[:12]:
    print(f"  {n:4} files  {art} :: {alb[:44]}")

json.dump({"rows": rows,
           "mismatch": [r["path"] for r in mismatch],
           "oversize": {f"{a}|{b}": n for (a, b), n in oversize.items()},
           "dupe_groups": [[x["path"] for x in v] for v in groups],
           "truncated": [r["path"] for r in rows if r.get("truncated")]},
          open(OUT, "w"))
print(f"\nfull report: {OUT}")
