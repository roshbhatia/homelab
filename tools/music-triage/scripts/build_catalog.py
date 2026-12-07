"""Build the per-artist decision catalog: evidence, verdict, justification, albums.

The verdict rests on two independent axes, because one number cannot separate the
cases that matter:

  personal engagement  - your Last.fm scrobbles, falling back to Apple plays.
                         Tested and trustworthy. Apple ALONE is not: the export is
                         a subset of the cloud library and contains zero Sonic
                         Youth despite 1,356 scrobbles.
  global stature       - Last.fm worldwide listeners. Separates "a real artist I
                         happen not to have played" from "obscure folder that
                         arrived by accident".

Signals deliberately NOT used, each having been tested and failed:
  absence from the Apple export - omits artists you demonstrably own
  Navidrome play counts         - only 105 played items library-wide
  date added to Lidarr          - 978 artists share one bulk-import day
  files per album               - Bladee 2.0 and Miles Davis 3.8 score worse than
                                  an artist named as a delete candidate

Albums for the "some" verdict are ranked by worldwide playcount, which puts
Illmatic above It Was Written where Deezer's streaming rank had them reversed.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
SYS = os.path.join(REPO, ".sysinit")
OUT = os.path.join(SYS, "catalog.json")
KEY = os.environ.get("LASTFM_API_KEY", "")
USER = os.environ.get("LASTFM_USER", "")
API = "https://ws.audioscrobbler.com/2.0/"

FULL_DISCOG_MIN = 100
NOTABLE_LISTENERS = 150_000
SOME_ALBUMS = 6

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\b(the|a|an)\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)

def album_key(s):
    """Collapse edition noise so 'Illmatic' and 'Illmatic (Reissue)' are one album."""
    s = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", s or "")
    s = re.sub(r"\b(deluxe|expanded|remaster(ed)?|anniversary|edition|version|"
               r"reissue|bonus|explicit|clean)\b", " ", s, flags=re.I)
    return norm(s)

def lfm(method, **params):
    if not KEY:
        return {}
    q = urllib.parse.urlencode({"method": method, "api_key": KEY,
                                "format": "json", "autocorrect": "1", **params})
    for n in range(3):
        try:
            req = urllib.request.Request(API + "?" + q,
                                         headers={"User-Agent": "music-triage/1.0"})
            return json.loads(urllib.request.urlopen(req, timeout=25).read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            time.sleep(2 * (n + 1))
        except Exception:
            time.sleep(2 * (n + 1))
    return {}

def top_albums(artist):
    """Worldwide playcount per album, best edition wins on a normalised key."""
    d = lfm("artist.gettopalbums", artist=artist, limit=60)
    out = {}
    for a in ((d.get("topalbums") or {}).get("album") or []):
        title = (a.get("name") or "").strip()
        if not title or title.lower() in ("(null)", "unknown album"):
            continue
        try:
            pc = int(a.get("playcount") or 0)
        except (TypeError, ValueError):
            continue
        k = album_key(title)
        if not k:
            continue
        if pc > out.get(k, (None, 0))[1]:
            out[k] = (title, pc)
    return sorted(out.values(), key=lambda t: -t[1])

def classify(r):
    """Return (verdict, confidence, justification). Verdicts: all | some | discard."""
    eng = max(r["lfm_user"], r["ap_plays"])
    listeners = r.get("lfm_listeners", 0)

    if r["jazz"]:
        return "all", "high", (
            "Jazz, protected by the curation spec: the archived decision keeps jazz "
            "as full discography and never cuts it.")
    if eng >= FULL_DISCOG_MIN:
        src = f"{r['lfm_user']} scrobbles" if r["lfm_user"] >= r["ap_plays"] \
              else f"{r['ap_plays']} Apple plays"
        return "all", "high", (
            f"You return to this artist: {src}, against a library median of 21. "
            "Demonstrated listening is the strongest signal available.")
    if eng > 0 and listeners >= NOTABLE_LISTENERS:
        return "some", "medium", (
            f"Played {eng} times, and a significant artist worldwide "
            f"({listeners:,} listeners). Worth a real catalogue, not everything.")
    if eng > 0:
        return "some", "low", (
            f"Played {eng} times but little global reach ({listeners:,} listeners). "
            "Some engagement, so keep the core and drop the rest.")
    if listeners >= NOTABLE_LISTENERS:
        return "some", "medium", (
            f"Never played, but {listeners:,} listeners worldwide means this is a "
            "real artist you may simply not have got to. Keep the canon.")
    return "discard", "low", (
        f"No plays anywhere and only {listeners:,} listeners worldwide. Nothing "
        "vouches for this folder — most likely an incidental acquisition.")

def main():
    rows = json.load(open(os.path.join(SYS, "artist-audit.json")))
    state = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [r for r in rows if r["name"] not in state]
    print(f"artists={len(rows)} cached={len(state)} todo={len(todo)}", flush=True)

    for i, r in enumerate(todo, 1):
        verdict, conf, why = classify(r)
        rec = {
            "artist": r["name"], "verdict": verdict, "confidence": conf,
            "justification": why, "genre": (r.get("genres") or "").split(",")[0].strip(),
            "jazz": r["jazz"], "albums_on_disk": r["albums"], "tracks": r["files"],
            "gb": r["gb"], "scrobbles": r["lfm_user"], "apple_plays": r["ap_plays"],
            "engagement": max(r["lfm_user"], r["ap_plays"]),
            "listeners": r.get("lfm_listeners", 0),
            "global_plays": r.get("lfm_global", 0),
            "album_picks": [],
        }
        if verdict == "some":
            picks = top_albums(r["name"])[:SOME_ALBUMS]
            rec["album_picks"] = [{"title": t, "global_plays": p} for t, p in picks]
            time.sleep(0.2)
        state[r["name"]] = rec
        if i % 25 == 0 or i == len(todo):
            json.dump(state, open(OUT, "w"), ensure_ascii=False, indent=1)
            print(f"[{i}/{len(todo)}] {verdict:7s} {r['name'][:34]}", flush=True)

    json.dump(state, open(OUT, "w"), ensure_ascii=False, indent=1)
    tally = {}
    for v in state.values():
        tally[v["verdict"]] = tally.get(v["verdict"], 0) + 1
    print(f"\n  catalog: {len(state)} artists -> {tally}", flush=True)
    print("CATALOG_DONE", flush=True)

if __name__ == "__main__":
    if not KEY:
        print("FATAL: LASTFM_API_KEY not set", file=sys.stderr)
        sys.exit(2)
    main()
