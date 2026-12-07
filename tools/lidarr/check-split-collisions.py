"""Decide which split albums are safe to consolidate and which would lose tracks.

A split is one Lidarr album whose files sit in several folders. Consolidating
means letting Lidarr rename every file into the album's canonical folder. That is
lossless ONLY when the folders hold different tracks. If two folders hold the same
track number, one file has to win and the other is gone.

Classification:
  DISJOINT   no track number appears twice. CRASH has 12 in one folder and 4 in
             another, together the 16 the album should have. Safe to consolidate.
  OVERLAP    the same track exists in more than one folder. Needs a choice about
             which copy survives, so it is NOT auto-consolidated.
  MULTIDISC  every folder shares one parent, e.g. .../Wish (1992)/Digital Media 01.
             That is correct layout, not a split. Leave alone.

Read-only.
"""
import collections
import os
import sqlite3
import subprocess

DB = "/storage/services/lidarr/config/lidarr.db"
SNAP = "/storage/tmp/lidarr-snapshot.db"
subprocess.run(["cp", DB, SNAP], check=True)
con = sqlite3.connect(f"file:{SNAP}?immutable=1", uri=True)

albums = dict(con.execute("SELECT Id, Title FROM Albums"))

files = collections.defaultdict(list)
for aid, path in con.execute("SELECT AlbumId, Path FROM TrackFiles"):
    files[aid].append(path)

tracknum = {}
q = """SELECT tf.Path, t.TrackNumber, t.MediumNumber
       FROM TrackFiles tf JOIN Tracks t ON t.TrackFileId = tf.Id"""
for path, tn, medium in con.execute(q):
    tracknum[path] = (medium, tn)

buckets = collections.Counter()
report = collections.defaultdict(list)

for aid, paths in files.items():
    if aid not in albums:
        continue
    dirs = {os.path.dirname(p) for p in paths}
    if len(dirs) < 2:
        continue
    if len({os.path.dirname(d) for d in dirs}) == 1 and len(dirs) > 1:
        parents = {os.path.dirname(d) for d in dirs}
        if parents and all(os.path.basename(d) != os.path.basename(list(parents)[0])
                           for d in dirs):
            buckets["MULTIDISC"] += 1
            report["MULTIDISC"].append((albums[aid], dirs, paths))
            continue
    seen = collections.Counter(tracknum.get(p, (0, 0)) for p in paths)
    overlap = [k for k, c in seen.items() if c > 1]
    kind = "OVERLAP" if overlap else "DISJOINT"
    buckets[kind] += 1
    report[kind].append((albums[aid], dirs, paths))

print("SPLIT ALBUM CLASSIFICATION")
for k in ("DISJOINT", "OVERLAP", "MULTIDISC"):
    print(f"  {k:10} {buckets[k]:4}")

for kind in ("DISJOINT", "OVERLAP"):
    print(f"\n--- {kind} ---")
    for title, dirs, paths in sorted(report[kind])[:25]:
        counts = collections.Counter(os.path.dirname(p) for p in paths)
        print(f"  {title!r}  ({len(paths)} files)")
        for d, n in sorted(counts.items()):
            print(f"      {n:3}  {d.replace('/music/', '')}")
