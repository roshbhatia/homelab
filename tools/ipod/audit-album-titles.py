"""Flag album folder names in the library that look wrong.

The device mirrors the library, so a bad album title on the iPod is a bad album
title in Lidarr. This reads the library and reports only — it changes nothing.

Written as a file rather than an inline heredoc on purpose: passing regexes
through `ssh "... <<'PY'"` lets the LOCAL shell eat things like \\$, which
silently turned one pattern into "$?" and crashed with "nothing to repeat".
"""
import collections
import os
import re
import sys

LIB = sys.argv[1] if len(sys.argv) > 1 else "/storage/services/lidarr/music"
AUDIO = (".mp3", ".flac", ".m4a", ".ogg", ".opus")

albums = []
for root, dirs, files in os.walk(LIB):
    dirs[:] = [d for d in dirs if not d.startswith(".")]
    if not any(f.lower().endswith(AUDIO) for f in files):
        continue
    rel = os.path.relpath(root, LIB).split(os.sep)
    if len(rel) == 2:
        albums.append((rel[0], rel[1], len([f for f in files if f.lower().endswith(AUDIO)])))

print(f"TOTAL_ALBUMS {len(albums)}")

SCENE = re.compile(r"\b(web|flac|mp3|320|v0|cbr|vbr|24bit|16bit|vinyl|rip|"
                   r"proper|repack|retail|kbps|itunes|qobuz|bandcamp)\b", re.I)
UNKNOWN = re.compile(r"\b(unknown|untitled|various artists)\b", re.I)

flags = collections.defaultdict(list)
for art, alb, n in albums:
    tag = f"{art} :: {alb}  ({n} tracks)"
    if SCENE.search(alb):
        flags["format or source tag in the title"].append(tag)
    if UNKNOWN.search(alb):
        flags["unknown or untitled"].append(tag)
    if len(alb) > 80:
        flags["very long title (>80 chars)"].append(tag)
    if alb != alb.strip() or "  " in alb:
        flags["stray whitespace"].append(tag)
    if not re.search(r"[A-Za-zÀ-￿]{2}", alb):
        flags["no letters in title"].append(tag)
    if alb.lower() == art.lower():
        flags["album title same as artist"].append(tag)
    if n == 1:
        flags["single-track album folder"].append(tag)

def norm(s):
    s = s.lower()
    s = re.sub(r"\((19|20)\d\d\)|\[(19|20)\d\d\]|\b(19|20)\d\d\b", "", s)
    s = re.sub(r"\b(deluxe|remaster(ed)?|edition|expanded|anniversary|explicit|"
               r"bonus|reissue|disc \d+|cd\d+)\b", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)

groups = collections.defaultdict(lambda: collections.defaultdict(list))
for art, alb, n in albums:
    groups[art][norm(alb)].append((alb, n))
dupes = [(a, v) for a, d in groups.items() for k, v in d.items() if len(v) > 1]

print(f"DUPLICATE_GROUPS {len(dupes)}")
for k, v in sorted(flags.items(), key=lambda x: -len(x[1])):
    print(f"{k.upper().replace(' ', '_')} {len(v)}")

print("\n--- duplicate album groups (same artist, same album after normalising) ---")
for art, v in sorted(dupes)[:60]:
    parts = " | ".join(f"{a} [{n}tr]" for a, n in v)
    print(f"  {art} :: {parts}")

print("\n--- flagged titles ---")
for k, v in sorted(flags.items(), key=lambda x: -len(x[1])):
    print(f"\n[{k}]  {len(v)}")
    for s in v[:25]:
        print(f"  {s}")
