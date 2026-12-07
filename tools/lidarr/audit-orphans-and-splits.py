"""Separate two problems that look identical on disk but need opposite fixes.

Both show up as "the same album appears twice", e.g. BRAT beside BRAT (2024).
They are not the same thing:

  ORPHAN  files on disk that Lidarr has no TrackFile row for. Dead weight from
          manual imports, old naming schemes, or moves that half-finished.
          Deleting them loses nothing, because the library index does not know
          they exist and nothing can play them through Lidarr.

  SPLIT   ONE Lidarr album whose tracks live in two or more folders. CRASH has
          12 tracks in "CRASH" and 4 in "CRASH (Deluxe)"; together they are the
          16 the album should have. Deleting the smaller folder here DESTROYS
          part of the album. The fix is a Lidarr rename, which moves the files
          into the album's canonical folder.

Treating a split as a duplicate is the expensive mistake, which is why this
reads Lidarr's own database rather than guessing from folder names.

Read-only. Copies the database first, because Lidarr holds it open.
"""
import collections
import os
import sqlite3
import subprocess
import sys

DB = "/storage/services/lidarr/config/lidarr.db"
SNAP = "/storage/tmp/lidarr-snapshot.db"
MUSIC = "/storage/services/lidarr/music"
AUDIO = (".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".ape", ".wv", ".aiff")

subprocess.run(["cp", DB, SNAP], check=True)
con = sqlite3.connect(f"file:{SNAP}?immutable=1", uri=True)

rows = con.execute("SELECT Path FROM TrackFiles").fetchall()
owned = {r[0] for r in rows}
print(f"lidarr TrackFile rows      : {len(owned):,}")

def to_host(p):
    return p.replace("/music/", MUSIC + "/", 1) if p.startswith("/music/") else p

owned_host = {to_host(p) for p in owned}

on_disk = set()
for root, dirs, files in os.walk(MUSIC):
    dirs[:] = [d for d in dirs if not d.startswith(".")]
    for f in files:
        if f.lower().endswith(AUDIO):
            on_disk.add(os.path.join(root, f))
print(f"audio files on disk        : {len(on_disk):,}")

orphans = on_disk - owned_host
missing = owned_host - on_disk
print(f"ORPHANS (disk, not in db)  : {len(orphans):,}")
print(f"MISSING (in db, not I/O)   : {len(missing):,}")

orphan_bytes = 0
orphan_dirs = collections.Counter()
for p in orphans:
    orphan_dirs[os.path.dirname(p)] += 1
    try:
        orphan_bytes += os.path.getsize(p)
    except OSError:
        pass
print(f"orphan bytes               : {orphan_bytes / 2**30:.1f} GiB")
print(f"orphan directories         : {len(orphan_dirs):,}")

whole = [d for d in orphan_dirs
         if not any(os.path.dirname(p) == d for p in owned_host)]
print(f"  fully orphaned folders   : {len(whole):,}")
print(f"  mixed folders            : {len(orphan_dirs) - len(whole):,}")

album_dirs = collections.defaultdict(set)
album_files = collections.Counter()
for album_id, path in con.execute("SELECT AlbumId, Path FROM TrackFiles"):
    album_dirs[album_id].add(os.path.dirname(to_host(path)))
    album_files[album_id] += 1
splits = {a: d for a, d in album_dirs.items() if len(d) > 1}
print(f"SPLIT ALBUMS (>1 folder)   : {len(splits):,}")

names = dict(con.execute("SELECT Id, Title FROM Albums"))
print("\n--- sample splits (these need a Lidarr rename, NOT deletion) ---")
for a, d in list(sorted(splits.items(), key=lambda x: -len(x[1])))[:15]:
    print(f"  {names.get(a, a)!r}")
    for x in sorted(d):
        print(f"      {x.replace(MUSIC + '/', '')}")

print("\n--- sample fully-orphaned folders (safe to remove) ---")
for d in sorted(whole, key=lambda x: -orphan_dirs[x])[:20]:
    print(f"  {orphan_dirs[d]:3} files  {d.replace(MUSIC + '/', '')}")

with open("/storage/tmp/orphan-dirs.txt", "w") as fh:
    for d in sorted(whole):
        fh.write(d + "\n")
print(f"\nfully-orphaned folder list written to /storage/tmp/orphan-dirs.txt")
