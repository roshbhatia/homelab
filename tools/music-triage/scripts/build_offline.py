"""Build web/library.json without the cluster.

build_library_beets.py needs du.txt, files.txt and a beets export captured against
the lidarr pod's /music mount. When the host is down that path is unavailable, and
triage stalls on an outage that has nothing to do with triage.

This builds the same shape from two snapshots already on the laptop:
  .sysinit/artist-audit.json  Lidarr per-artist album/track/size counts plus genres
  .sysinit/apple-plays.json   play counts and track counts from the Apple export

What it cannot supply is the per-album breakdown, so the "keep some" album picker
has nothing to show. Artist-level delete/keep still works, which is the decision
being churned through. Re-run build_library_beets.py once the host is back to get
album detail again.
"""
import json
import os
import re
import unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
AUDIT = os.path.join(REPO, ".sysinit", "artist-audit.json")
APPLE = os.path.join(REPO, ".sysinit", "apple-plays.json")
COLLAB_RE = re.compile(r"\b(?:feat|ft|featuring|vs|with|presents|&)\b|,", re.I)
FULL_DISCOG_MIN = 100

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\b(the|a|an)\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)

def primary_genre(genres):
    """First listed genre, title-cased. Lidarr orders these broad-to-narrow."""
    if not genres:
        return "Unknown"
    first = genres.split(",")[0].strip()
    return first.title() if first else "Unknown"

audit = json.load(open(AUDIT))
apple = json.load(open(APPLE))
ap_plays = {norm(k): v for k, v in apple["plays"].items()}
ap_tracks = {norm(k): v for k, v in apple["tracks"].items()}

artists = []
tot_alb = tot_trk = 0
tot_kb = 0.0
for r in audit:
    n = norm(r["name"])
    kb = r["gb"] * 1024 * 1024
    artists.append({
        "name": r["name"],
        "tracks": r["files"],
        "albums": [],
        "size_mb": round(kb / 1024, 1),
        "album_count": r["albums"],
        "collab": bool(COLLAB_RE.search(r["name"])),
        "various": r["name"].lower().startswith("various"),
        "untagged": not r.get("genres"),
        "on_disk": True,
        "wanted": n in ap_tracks,
        "apple_plays": ap_plays.get(n, 0),
        "apple_loved": 0,
        "apple_tracks": ap_tracks.get(n, 0),
        "apple_missing": [],
        "feats": [],
        "genre": primary_genre(r.get("genres")),
        "genres_all": [g.strip() for g in (r.get("genres") or "").split(",") if g.strip()],
        "jazz": r.get("jazz", False),
        "lidarr_id": r.get("id"),
        "lfm_user": r.get("lfm_user", 0),
        "engagement": max(r.get("lfm_user", 0), r.get("ap_plays", 0)),
        "protected": r.get("jazz", False)
                     or max(r.get("lfm_user", 0), r.get("ap_plays", 0)) >= FULL_DISCOG_MIN,
    })
    tot_alb += r["albums"]
    tot_trk += r["files"]
    tot_kb += kb

have = {norm(a["name"]) for a in artists}
acquire = 0
for name, ntr in apple["tracks"].items():
    if norm(name) in have or not name.strip():
        continue
    acquire += 1
    artists.append({
        "name": name, "tracks": 0, "albums": [], "size_mb": 0.0, "album_count": 0,
        "collab": bool(COLLAB_RE.search(name)), "various": False, "untagged": False,
        "on_disk": False, "wanted": True,
        "apple_plays": apple["plays"].get(name, 0), "apple_loved": 0,
        "apple_tracks": ntr, "apple_missing": [], "feats": [],
        "genre": "Unknown", "genres_all": [], "jazz": False, "lidarr_id": None,
    })

on_disk = [a for a in artists if a["on_disk"]]
by_genre = Counter(a["genre"] for a in on_disk)
out = {
    "totals": {
        "artists": len(on_disk), "albums": tot_alb, "tracks": tot_trk,
        "size_gb": round(tot_kb / 1024 / 1024, 1),
    },
    "apple": {
        "roster": len(apple["tracks"]),
        "wanted_on_disk": sum(1 for a in on_disk if a["wanted"]),
        "on_disk_not_wanted": sum(1 for a in on_disk if not a["wanted"]),
        "acquire": acquire,
    },
    "source": "offline: lidarr audit + apple export",
    "untagged_artists": sum(1 for a in on_disk if a["untagged"]),
    "merge_candidates": [],
    "genres": [{"name": g, "artists": c} for g, c in by_genre.most_common()],
    "artists": artists,
}
json.dump(out, open(os.path.join(ROOT, "web", "library.json"), "w"),
          ensure_ascii=False, indent=0)
print("TOTALS", out["totals"])
print("genres:", len(by_genre), "| acquire targets:", acquire)
