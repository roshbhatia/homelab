"""Find one song held in SEVERAL album folders and keep the best single copy.

WHAT THIS CATCHES THAT dedupe-collisions.py DOES NOT

That tool only sees two files racing for one name inside ONE folder. The
reported problem is different: a track arrives again via a remaster, a deluxe
edition and a greatest-hits, so it sits in three or four DIFFERENT album
folders under the same artist. No filename ever collides, so nothing flags it.

WHICH COPY SURVIVES, AND WHY NOT SIMPLY THE BIGGEST

Keeping whichever file is largest gouges holes in real albums: if a track is on
its original album and on a compilation, and the compilation rip happens to be
a few kB bigger, the original album loses a track and is left incomplete. So
copies are scored, in order:

  1. the file's FOLDER matches its album TAG — it is where it belongs
  2. not flagged as a compilation (TCMP)
  3. the earlier release date — the original issue, not the reissue
  4. the larger audio payload

Rule 1 does the real work. Blood Orange's "Cupid Deluxe" folder holds tracks
tagged album="Essex Honey" at identical durations, so the copy to drop is the
one whose folder disagrees with its own tag. An earlier version ranked by "the
album with more tracks" instead, which reaches the same verdict here but is
backwards in general: it rewards precisely the dumping grounds that absorbed
other albums.

SAME 5s RULE AS THE COLLISION PASS

Two files are the same song when artist and title agree and duration agrees
within 5s — the knee measured across this library's collisions. Titles carrying
a variant marker (live, remix, acoustic, demo...) are SKIPPED entirely rather
than stripped, because "Intro" and "Interlude" are whole track names on plenty
of records and stripping empties them.

Culled files are MOVED, never deleted.

USAGE
    dedupe-across-albums.py <metadata-audit.json> [--apply]
"""
import collections
import json
import os
import re
import shutil
import sys

from mutagen.id3 import ID3
from mutagen.mp3 import MP3

LIB = "/storage/services/lidarr/music"
CULL = "/storage/services/.cull/cross-album"
TOLERANCE = 5.0

VARIANT = re.compile(
    r"\b(live|remix|instrumental|acoustic|demo|edit|version|mix|remaster(ed)?|"
    r"radio|extended|reprise|interlude|skit|intro|outro|karaoke|a ?cappella)\b",
    re.I)

PLACEHOLDER = re.compile(
    r"^[\[\(\{]?\s*(silence|blank|untitled|unknown|no title|none|"
    r"track\s*\d*|audio\s*track\s*\d*|\d+)\s*[\]\)\}]?$", re.I)

MAX_CLUSTER = 8

def norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())

def duration(path):
    try:
        return float(MP3(path).info.length) or None
    except Exception:
        return None

def audio_len(path):
    try:
        off = ID3(path).size
    except Exception:
        off = 0
    return os.path.getsize(path) - off

def is_comp(path):
    try:
        return bool(ID3(path).get("TCMP"))
    except Exception:
        return False

def main():
    rows = json.load(open(sys.argv[1]))["rows"]
    apply = "--apply" in sys.argv

    by_song = collections.defaultdict(list)
    for r in rows:
        t = r["title"]
        if not t or VARIANT.search(t) or PLACEHOLDER.match(t.strip()):
            continue
        a = norm(r["albumartist"] or r["artist"] or r["folder_artist"])
        if not a or not norm(t):
            continue
        by_song[(a, norm(t))].append(r)

    groups = 0
    culled = 0
    freed = 0
    examples = []
    oversized = []

    for (_a, _t), items in by_song.items():
        folders = {(r["folder_artist"], r["folder_album"]) for r in items}
        if len(folders) < 2:
            continue

        scored = []
        for r in items:
            p = os.path.join(LIB, r["path"])
            if not os.path.exists(p):
                continue
            d = r.get("dur") or duration(p)
            if not d:
                continue
            scored.append((r, p, d))
        if len(scored) < 2:
            continue

        used = set()
        for i, (ri, pi, di) in enumerate(scored):
            if i in used:
                continue
            cluster = [(ri, pi, di)]
            used.add(i)
            for j in range(i + 1, len(scored)):
                if j in used:
                    continue
                rj, pj, dj = scored[j]
                if abs(di - dj) <= TOLERANCE:
                    cluster.append((rj, pj, dj))
                    used.add(j)
            if len(cluster) < 2:
                continue
            if len({(r["folder_artist"], r["folder_album"])
                    for r, _, _ in cluster}) < 2:
                continue

            if len(cluster) > MAX_CLUSTER:
                oversized.append((ri["title"][:40], len(cluster)))
                continue
            groups += 1
            ranked = sorted(cluster, key=lambda c: (
                norm(c[0]["album"]) != norm(c[0]["folder_album"]),
                is_comp(c[1]),
                c[0]["date"][:4] or "9999",
                -audio_len(c[1]),
            ))
            keeper = ranked[0]
            if len(examples) < 10:
                examples.append((
                    keeper[0]["title"][:34],
                    keeper[0]["folder_album"][:26],
                    [c[0]["folder_album"][:26] for c in ranked[1:]]))
            for r, p, _d in ranked[1:]:
                culled += 1
                freed += os.path.getsize(p)
                if apply:
                    out = os.path.join(CULL, r["path"])
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    try:
                        shutil.move(p, out)
                    except Exception:
                        culled -= 1

    verb = "culled" if apply else "would cull"
    print(f"songs held in >1 album folder : {groups:,}")
    print(f"{verb} redundant copies      : {culled:,}")
    print(f"space reclaimed               : {freed / 2**30:.1f} GiB")
    if examples:
        print("\nkept the fuller album, culled from the rest:")
        for title, keep, drop in examples:
            print(f"  {title:36} keep {keep:28} drop {', '.join(drop)[:44]}")
    if oversized:
        print(f"\nreported, NOT culled — cluster larger than {MAX_CLUSTER}:")
        for title, n in oversized[:10]:
            print(f"  {title:42} {n} copies")
    if apply:
        print(f"\nculled files moved to {CULL}")
    else:
        print("\nDRY RUN — pass --apply to cull")

if __name__ == "__main__":
    main()
