"""Turn the TUI's decisions into a reviewable plan. Writes nothing under /music.

    uv run --script scripts/apply_tui.py            # plan only
    uv run --script scripts/apply_tui.py --write    # emit out/prune.sh + out/backfill.tsv

The plan has three parts:
  discard   every album folder for that artist is set aside
  some      folders NOT in the artist's keep list are set aside
  all       nothing is touched
  backfill  releases in a keep list with no folder on disk -> acquisition queue

SET ASIDE MEANS MOVED, NOT DELETED. /music sits on a mirrored pool with NO
snapshots — `zfs list -t snapshot` returns nothing — so a delete is permanent.
Everything goes to /music/.pruned/<artist>/<album>, which is a dot-dir and so is
skipped by the library scanners, the transcode job and the importers.

Album matching is normalised on both sides, because the same album appears on disk
as "Album", "Album (1998)" and "Album (Remastered)" in this library. The
transliteration problem is real too: Varg2TM and Varg²™ are one artist.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import unicodedata
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
SYS = os.path.join(REPO, ".sysinit")
DEC = os.path.join(SYS, "decisions-tui.json")
OUT = os.path.join(ROOT, "out")
NS = "lidarr"
AUDIO = (".flac", ".mp3", ".m4a", ".opus", ".ogg", ".wav", ".ape", ".wv", ".aiff", ".aif")

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", s)
    s = re.sub(r"\b(deluxe|expanded|special|remaster(ed)?|anniversary|edition|"
               r"version|reissue|bonus|explicit|clean|mono|stereo|the|a|an)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)

def pod():
    out = subprocess.run(
        ["kubectl", "get", "pod", "-n", NS, "--field-selector=status.phase=Running",
         "-o", "name"], capture_output=True, text=True, timeout=60).stdout
    for line in out.split():
        if line.startswith("pod/lidarr-"):
            return line.split("/", 1)[1]
    raise SystemExit("no running lidarr pod")

def index_music(p):
    """artist_norm -> {album_norm: [(real_artist_dir, real_album_dir, nfiles)]}"""
    script = (
        'find /music -mindepth 2 -maxdepth 2 -type d ! -path "*/.*" 2>/dev/null | '
        'while IFS= read -r d; do '
        'n=$(find "$d" -maxdepth 1 -type f \\( ' +
        " -o ".join(f'-iname "*{e}"' for e in AUDIO) +
        ' \\) 2>/dev/null | wc -l); printf "%s\\t%s\\n" "$n" "$d"; done')
    out = subprocess.run(["kubectl", "exec", "-n", NS, p, "--", "sh", "-c", script],
                         capture_output=True, text=True, timeout=900).stdout
    idx = defaultdict(lambda: defaultdict(list))
    total = 0
    for line in out.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2 or not parts[0].strip().isdigit():
            continue
        n, path = int(parts[0]), parts[1]
        rel = path[len("/music/"):] if path.startswith("/music/") else path
        if "/" not in rel:
            continue
        art, alb = rel.split("/", 1)
        idx[norm(art)][norm(alb)].append((art, alb, n))
        total += 1
    return idx, total

def main():
    write = "--write" in sys.argv
    dec = json.load(open(DEC))
    p = pod()
    print(f"indexing /music via {p} …", flush=True)
    idx, nfolders = index_music(p)
    print(f"  {nfolders} album folders across {len(idx)} artist folders", flush=True)

    prune, backfill, keep = [], [], 0
    unmatched_artists = []
    for name, d in dec.items():
        verdict = d["verdict"]
        folders = idx.get(norm(name))
        if not folders:
            if verdict != "all":
                unmatched_artists.append((name, verdict))
            continue
        if verdict == "all":
            keep += sum(len(v) for v in folders.values())
            continue
        wanted = {norm(t) for t in (d.get("keep_albums") or [])} \
            if verdict == "some" else set()
        for alb_norm, entries in folders.items():
            for art_dir, alb_dir, n in entries:
                if verdict == "some" and alb_norm in wanted:
                    keep += 1
                    continue
                prune.append({"artist": name, "artist_dir": art_dir,
                              "album_dir": alb_dir, "files": n, "verdict": verdict})
        if verdict == "some":
            have = set(folders.keys())
            for t in (d.get("keep_albums") or []):
                if norm(t) not in have:
                    backfill.append({"artist": name, "album": t})

    os.makedirs(OUT, exist_ok=True)
    json.dump({"prune": prune, "backfill": backfill},
              open(os.path.join(OUT, "plan.json"), "w"), indent=1, ensure_ascii=False)

    byv = defaultdict(lambda: [0, 0])
    for x in prune:
        byv[x["verdict"]][0] += 1
        byv[x["verdict"]][1] += x["files"]
    print(f"\n  KEEP   {keep} folders")
    for v, (nf, nfi) in sorted(byv.items()):
        print(f"  PRUNE  {nf:5d} folders / {nfi:6d} files   from '{v}' artists")
    print(f"  BACKFILL {len(backfill)} releases wanted but absent")
    print(f"  artists decided but with no folder on disk: {len(unmatched_artists)}")

    if not write:
        print(f"\n  plan written to {OUT}/plan.json — rerun with --write to emit scripts")
        return

    with open(os.path.join(OUT, "prune.sh"), "w") as f:
        f.write("#!/bin/sh\n# Reversible: MOVES folders to /music/.pruned, never deletes.\n"
                "# usage: sh prune.sh dry | sh prune.sh run\n"
                'MODE="${1:-dry}"\n')
        for x in prune:
            src = f"/music/{x['artist_dir']}/{x['album_dir']}"
            dst = f"/music/.pruned/{x['artist_dir']}"
            f.write(f'if [ "$MODE" = run ]; then mkdir -p {shlex.quote(dst)} && '
                    f'mv -n {shlex.quote(src)} {shlex.quote(dst)}/ ; '
                    f"else printf 'would move %s\\n' {shlex.quote(src)}; fi\n")
    with open(os.path.join(OUT, "backfill.tsv"), "w") as f:
        for b in backfill:
            f.write(f"{b['artist']}\t{b['album']}\n")
    print(f"\n  wrote {OUT}/prune.sh and {OUT}/backfill.tsv")
    print("  review prune.sh, then run it INSIDE the lidarr pod:")
    print(f"    kubectl exec -i -n {NS} {p} -- sh -s dry < {OUT}/prune.sh | head")

if __name__ == "__main__":
    main()
