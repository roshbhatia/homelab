"""Run the dumping-ground identifier across every affected folder.

WHAT A DUMPING GROUND IS

One folder, one album tag, several releases inside. `Autechre/amber` is an
11-track album holding 191 files; `Casiopea/4×4` holds 308. Rockbox browses its
Database by tag, so each one shows up as a single album containing dozens of
unrelated tracks. 176 such folders hold 11,031 tracks, 13% of the library.

HOW THEY ARE DETECTED

Repeated track numbers, not folder size. A genuine box set numbers sequentially
or per disc; a dumping ground has five separate files all called `01`. Size alone
flags `John Lennon/Signature Box` and `Neil Young Archives Vol. III`, which are
real box sets and must be left alone.

WHY THIS IS SLOW AND WHY IT MUST STAY SLOW

MusicBrainz asks for one request per second and blocks clients that ignore it.
The artist discography cache is what makes this bearable: many folders share an
artist, and a cached discography costs nothing.

Resumable. A folder whose proposal already exists is skipped, so it can be
killed and restarted. Writes proposals only — applying is a separate gated step,
and `storage/services@pre-metadata-repair` makes that step reversible.

USAGE
    batch-identify.py <dumping-grounds.txt>     # one "Artist/Album" per line
"""
import json
import os
import re
import subprocess
import sys

LIB = "/storage/services/lidarr/music"
OUTDIR = "/storage/tmp/splits"
IDENT = "/storage/tmp/identify-dumping-ground.py"

def norm(s):
    s = re.sub(r"[\(\[].*?[\)\]]", "", s)
    return re.sub(r"[^a-z0-9]+", "", s.lower())

def main():
    targets = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    os.makedirs(OUTDIR, exist_ok=True)
    print(f"{len(targets)} dumping grounds to identify")

    done = skipped = failed = 0
    for i, rel in enumerate(targets, 1):
        parts = rel.split("/", 1)
        if len(parts) != 2:
            print(f"[{i}/{len(targets)}] skip (not artist/album): {rel}")
            skipped += 1
            continue
        artist, album = parts
        out = os.path.join(OUTDIR, f"split-{norm(artist)}-{norm(album)}.json")
        if os.path.exists(out):
            skipped += 1
            continue
        try:
            r = subprocess.run(
                [sys.executable, IDENT, artist, album],
                capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            print(f"[{i}/{len(targets)}] TIMEOUT {rel}")
            failed += 1
            continue
        src = f"/storage/tmp/split-{norm(artist)}-{norm(album)}.json"
        if os.path.exists(src):
            os.replace(src, out)
            try:
                d = json.load(open(out))
                n = sum(len(v) for v in d["assign"].values())
                print(f"[{i}/{len(targets)}] {len(d['assign'])} releases, "
                      f"{n} placed, {len(d['unmatched'])} unmatched  {rel[:52]}")
            except Exception:
                pass
            done += 1
        else:
            tail = (r.stderr or r.stdout or "").strip().splitlines()[-1:] or [""]
            print(f"[{i}/{len(targets)}] FAILED {rel[:44]} :: {tail[0][:60]}")
            failed += 1

    print(f"\nidentified {done}, skipped {skipped}, failed {failed}")
    print(f"proposals in {OUTDIR} — nothing modified")

if __name__ == "__main__":
    main()
