"""Attach a typed release list — albums, EPs and standalone singles — to each artist.

The first cut ranked albums only, which loses two things that matter here. Artists
in this library release heavily outside the album format: Knxwledge has 180 entries,
Bladee 91, and a rap or electronic catalogue is often EPs and loosies rather than
LPs. Ranking albums alone silently proposes discarding most of what such an artist
actually made.

Two sources, each for what it is good at:
  Deezer   release TYPE (album / ep / single). Last.fm does not distinguish.
  Last.fm  worldwide playcount. Deezer's ordering is newest-first and its track
           rank measures current streaming, which favours a recent hit over a
           canonical record.

A single is only offered when it is STANDALONE — not a track already carried by a
recommended album. Otherwise every hit single reappears as a duplicate of an album
the listener is already keeping.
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
CATALOG = os.path.join(SYS, "catalog.json")
KEY = os.environ.get("LASTFM_API_KEY", "")

MAX_ALBUMS = 8
MAX_EPS = 4
MAX_SINGLES = 4
REL_FLOOR = 0.02

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\b(the|a|an)\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)

def rkey(s):
    """Collapse edition noise so one release is one row."""
    s = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", s or "")
    s = re.sub(r"\b(deluxe|expanded|special|remaster(ed)?|anniversary|edition|"
               r"version|reissue|bonus|explicit|clean|ep|single)\b", " ", s, flags=re.I)
    return norm(s)

def get(url, tries=3):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "music-triage/1.0"})
            return json.loads(urllib.request.urlopen(req, timeout=25).read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            time.sleep(2 * (n + 1))
        except Exception:
            time.sleep(2 * (n + 1))
    return {}

def lastfm_plays(artist):
    if not KEY:
        return {}
    q = urllib.parse.urlencode({"method": "artist.gettopalbums", "artist": artist,
                                "api_key": KEY, "format": "json",
                                "autocorrect": "1", "limit": 100})
    d = get("https://ws.audioscrobbler.com/2.0/?" + q)
    out = {}
    for a in ((d.get("topalbums") or {}).get("album") or []):
        t = (a.get("name") or "").strip()
        if not t or t.lower() in ("(null)", "unknown album"):
            continue
        try:
            pc = int(a.get("playcount") or 0)
        except (TypeError, ValueError):
            continue
        k = rkey(t)
        if k and pc > out.get(k, 0):
            out[k] = pc
    return out

def lastfm_bio(artist):
    """A short factual description, fetched not generated.

    Deciding on an unfamiliar artist from a name and a playcount is guesswork —
    "Helvetia" or "Key!" tell you nothing. Last.fm's wiki summary says who they
    are and what they play, which is the missing context on almost every card.
    Deterministic on purpose: the model may reason ABOUT this text, but the text
    itself is retrieved, so a card never shows an invented biography.
    """
    if not KEY:
        return "", []
    q = urllib.parse.urlencode({"method": "artist.getinfo", "artist": artist,
                                "api_key": KEY, "format": "json", "autocorrect": "1"})
    d = get("https://ws.audioscrobbler.com/2.0/?" + q)
    a = (d or {}).get("artist") or {}
    bio = ((a.get("bio") or {}).get("summary") or "")
    bio = re.sub(r"<a href=.*?</a>", "", bio)
    bio = re.sub(r"\s+", " ", bio).strip()
    tags = [t.get("name") for t in ((a.get("tags") or {}).get("tag") or []) if t.get("name")]
    similar = [s.get("name") for s in ((a.get("similar") or {}).get("artist") or [])
               if s.get("name")]
    return bio[:600], (tags[:6], similar[:6])

def lastfm_titles(artist):
    """Display titles keyed the same way as the playcounts, so the card can show
    the real name rather than the normalised key."""
    if not KEY:
        return {}
    q = urllib.parse.urlencode({"method": "artist.gettopalbums", "artist": artist,
                                "api_key": KEY, "format": "json",
                                "autocorrect": "1", "limit": 100})
    d = get("https://ws.audioscrobbler.com/2.0/?" + q)
    out = {}
    best = {}
    for a in ((d.get("topalbums") or {}).get("album") or []):
        t = (a.get("name") or "").strip()
        k = rkey(t)
        if not k:
            continue
        try:
            pc = int(a.get("playcount") or 0)
        except (TypeError, ValueError):
            pc = 0
        if pc >= best.get(k, -1):
            best[k] = pc
            out[k] = t
    return out

def deezer_releases(artist):
    s = get("https://api.deezer.com/search/artist?q="
            + urllib.parse.quote(artist) + "&limit=8")
    cands = s.get("data") or []
    if not cands:
        return []
    exact = [c for c in cands if norm(c.get("name", "")) == norm(artist)]
    a = max(exact or cands, key=lambda c: c.get("nb_fan") or 0)
    alb = get(f"https://api.deezer.com/artist/{a['id']}/albums?limit=200")
    out, seen = [], set()
    for x in alb.get("data", []):
        title = (x.get("title") or "").strip()
        k = rkey(title)
        if not k or k in seen:
            continue
        seen.add(k)
        rt = (x.get("record_type") or "album").lower()
        if rt not in ("album", "ep", "single"):
            rt = "album"
        out.append({"title": title, "key": k, "type": rt,
                    "year": (x.get("release_date") or "")[:4]})
    return out

def build(artist):
    """Last.fm supplies the catalogue, Deezer supplies the type.

    It was the other way round, and that quietly gutted any artist Deezer does not
    carry properly. Adrian von Ziegler returned ONE Deezer release against 91 on
    Last.fm — 25 albums sit on disk — so the card recommended a single remix at 514
    plays and nothing else. Self-released and independent artists are exactly the
    ones a streaming catalogue under-represents, and exactly the ones worth getting
    right here.

    Deezer is still the only source of album/ep/single, so its types are overlaid
    where a title matches. Anything it does not know defaults to album, which is
    the safe assumption: it keeps the release in the running rather than filing it
    as a single and hiding it behind the standalone rule.
    """
    typed = {r["key"]: r for r in deezer_releases(artist)}
    plays = lastfm_plays(artist)
    titles = lastfm_titles(artist)

    rels = []
    for k, pc in plays.items():
        d = typed.get(k)
        rels.append({
            "title": (d or {}).get("title") or titles.get(k, k),
            "key": k,
            "type": (d or {}).get("type", "album"),
            "year": (d or {}).get("year", ""),
            "plays": pc,
        })
    for k, d in typed.items():
        if k not in plays:
            rels.append({**d, "plays": 0})
    top = max([r["plays"] for r in rels] or [0])
    floor = top * REL_FLOOR

    picked = {"album": 0, "ep": 0, "single": 0}
    caps = {"album": MAX_ALBUMS, "ep": MAX_EPS, "single": MAX_SINGLES}
    kept_album_keys = set()
    for r in sorted(rels, key=lambda r: (-r["plays"], r["title"])):
        t = r["type"]
        under_cap = picked[t] < caps[t]
        clears = r["plays"] >= floor and r["plays"] > 0
        standalone = t != "single" or r["key"] not in kept_album_keys
        ok = under_cap and clears and standalone
        if ok:
            r["reason"] = {"album": "top album by worldwide plays",
                           "ep": "EP played comparably to the albums",
                           "single": "standalone single, not on a kept album"}[t]
        elif not clears:
            share = (r["plays"] / top * 100) if top else 0
            r["reason"] = f"only {share:.1f}% of this artist's biggest release"
        elif not standalone:
            r["reason"] = "single already covered by a kept album"
        else:
            r["reason"] = f"past the {caps[t]}-{t} cap"
        r["recommended"] = bool(ok)
        if ok:
            picked[t] += 1
            if t == "album":
                kept_album_keys.add(r["key"])
    rels.sort(key=lambda r: ({"album": 0, "ep": 1, "single": 2}[r["type"]], -r["plays"]))
    return rels

def main():
    cat = json.load(open(CATALOG))
    todo = [a for a, c in cat.items() if "releases" not in c or "bio" not in c]
    print(f"artists={len(cat)} todo={len(todo)}", flush=True)
    for i, name in enumerate(todo, 1):
        try:
            if "releases" not in cat[name]:
                cat[name]["releases"] = build(name)
            bio, (tags, similar) = lastfm_bio(name)
            cat[name]["bio"] = bio
            cat[name]["tags"] = tags
            cat[name]["similar"] = similar
        except Exception as e:
            cat[name]["releases"] = []
            print(f"  {name}: {type(e).__name__} {e}", flush=True)
        time.sleep(0.25)
        if i % 20 == 0 or i == len(todo):
            json.dump(cat, open(CATALOG, "w"), ensure_ascii=False, indent=1)
            rels = cat[name].get("releases") or []
            rec = sum(1 for r in rels if r["recommended"])
            print(f"[{i}/{len(todo)}] {name[:30]:32s} {len(rels):3d} releases, "
                  f"{rec} recommended", flush=True)
    json.dump(cat, open(CATALOG, "w"), ensure_ascii=False, indent=1)
    print("RELEASES_DONE", flush=True)

if __name__ == "__main__":
    if not KEY:
        print("FATAL: LASTFM_API_KEY not set", file=sys.stderr)
        sys.exit(2)
    main()
