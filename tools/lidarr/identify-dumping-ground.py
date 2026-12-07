"""Work out which release each file in a mixed-up album folder really belongs to.

THE PROBLEM THIS SOLVES

Soulseek folders arrive as dumping grounds: one directory, one album tag, several
releases inside. `Alexisonfire/Alexisonfire` holds 47 files all tagged
album="Alexisonfire" date=2014 — actually five releases spanning 2002 to 2010.
Rockbox builds its Database from tags, so every one of those collapses into a
single album on the device. That is the "later albums appear under earlier ones"
symptom.

WHY MATCH ON TITLE AND NOT FINGERPRINT

AcoustID would be more rigorous, but it needs fpcalc, an API key, and a network
round trip per file — and it returns nothing for the bootlegs and obscure rips
that make up much of this library. Track titles are already present and are
enough to place a file on a release when the artist's discography is known.
Files that stay unmatched are REPORTED, never guessed at.

WHY THIS IS READ-ONLY

Three independent reviews of the plan that preceded this tool converged on the
same finding: writing tags from an unverified mapping laminates the error into
the files and destroys the only record of what they were. So this prints a
proposed mapping and writes JSON. Applying it is a separate, gated step, and
`storage/services@pre-metadata-repair` exists so that step is reversible.

USAGE
    audit/identify-dumping-ground.py "<artist folder>" "<album folder>"
"""
import collections
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

LIB = "/storage/services/lidarr/music"
UA = "homelab-metadata-repair/1.0 (personal library maintenance)"
MB = "https://musicbrainz.org/ws/2"

def norm(s):
    s = re.sub(r"[\(\[].*?[\)\]]", "", s)
    return re.sub(r"[^a-z0-9]+", "", s.lower())

def tags_of(path):
    """(title, track number) from the file's own tags, or (None, None).

    Read lazily and tolerantly: a folder full of untagged rips must still fall
    back to filenames rather than abort the whole identification.
    """
    try:
        from mutagen.id3 import ID3
        t = ID3(path)
    except Exception:
        return None, None
    title = t.get("TIT2")
    num = t.get("TRCK")
    title = str(title).strip() if title else None
    try:
        num = int(str(num).split("/")[0].strip()) if num else None
    except Exception:
        num = None
    return (title or None), num

def mb(path, **params):
    params["fmt"] = "json"
    url = f"{MB}/{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    time.sleep(1.1)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def releases_for(artist):
    """Every release for the artist WITH its track listing, in ~3 requests.

    The obvious implementation — list release groups, then fetch each group's
    tracks — costs two requests per release group. A prolific artist has fifty or
    more, so that is 100+ requests at MusicBrainz's mandatory 1/sec, and the first
    artist alone took 3m40s. Across 175 folders it projected to nearly nine hours.

    `browse` on release with inc=recordings returns up to 100 releases and their
    complete track listings in ONE response, so an artist costs 2-3 requests
    instead of 100.
    """
    res = mb("artist", query=f'artist:"{artist}"', limit=5)
    arts = res.get("artists") or []
    if not arts:
        return []
    mbid = arts[0]["id"]

    out, offset = [], 0
    while True:
        page = mb("release", artist=mbid, inc="recordings+release-groups",
                  limit=100, offset=offset)
        rels = page.get("releases") or []
        for rel in rels:
            rg = rel.get("release-group") or {}
            if rg.get("primary-type") not in ("Album", "EP", "Single", None):
                continue
            tracks = []
            for medium in rel.get("media", []):
                for t in medium.get("tracks", []):
                    tracks.append((t.get("position"), t.get("title", "")))
            if not tracks:
                continue
            out.append({"title": rg.get("title") or rel.get("title", ""),
                        "date": (rg.get("first-release-date")
                                 or rel.get("date") or "")[:4],
                        "id": rg.get("id", ""),
                        "type": rg.get("primary-type"),
                        "secondary": rg.get("secondary-types") or [],
                        "tracks": tracks})
        offset += len(rels)
        if not rels or offset >= (page.get("release-count") or 0):
            break
        if offset > 2000:
            break
    return out

def rank(rg):
    """Lower sorts first. A studio album beats a single, a live set or a comp.

    Without this the matcher takes whichever release it happened to see first,
    and a title like "Accidents" lands on a 2022 live release instead of the 2004
    studio album it actually comes from. Singles are the worst offenders: a hit
    exists as a single, on its album, and on every compilation since.
    """
    sec = {s.lower() for s in rg["secondary"]}
    if sec & {"live", "compilation", "remix", "dj-mix", "mixtape/street"}:
        base = 3
    elif rg["type"] == "Album":
        base = 0
    elif rg["type"] == "EP":
        base = 1
    else:
        base = 2
    return (base, rg["date"] or "9999")

def tracks_for(rg_id):
    try:
        rel = mb("release", **{"release-group": rg_id, "limit": 1,
                               "inc": "recordings"})
    except Exception:
        return []
    rs = rel.get("releases") or []
    if not rs:
        return []
    try:
        detail = mb(f"release/{rs[0]['id']}", inc="recordings")
    except Exception:
        return []
    titles = []
    for medium in detail.get("media", []):
        for t in medium.get("tracks", []):
            titles.append((t.get("position"), t.get("title", "")))
    return titles

def main():
    artist_dir, album_dir = sys.argv[1], sys.argv[2]
    folder = os.path.join(LIB, artist_dir, album_dir)
    files = sorted(f for f in os.listdir(folder)
                   if f.lower().endswith((".mp3", ".flac")))
    print(f"{len(files)} files in {artist_dir}/{album_dir}")

    print("fetching discography from musicbrainz…")
    rgs = releases_for(artist_dir)
    print(f"  {len(rgs)} releases with track listings")

    index = collections.defaultdict(list)
    for rg in rgs:
        for pos, title in rg["tracks"]:
            index[norm(title)].append((rg, pos))

    assign = collections.defaultdict(list)
    unmatched = []
    for f in files:
        stem = os.path.splitext(f)[0]
        m = re.match(r"^\s*(\d+)[\s.\-_]+(.*)$", stem)
        filenum, title = (int(m.group(1)), m.group(2)) if m else (None, stem)
        tag_title, tag_num = tags_of(os.path.join(folder, f))
        if tag_title:
            title = tag_title
        if tag_num:
            filenum = tag_num
        cands = index.get(norm(title), [])
        if not cands:
            unmatched.append(f)
            continue
        exact = [c for c in cands if filenum and c[1] == filenum]
        pool = exact or cands
        rg, pos = min(pool, key=lambda c: rank(c[0]))
        assign[(rg["title"], rg["date"])].append((pos, f))

    print(f"\nPROPOSED SPLIT — {len(assign)} releases, {len(unmatched)} unmatched")
    for (title, date), items in sorted(assign.items(), key=lambda x: x[0][1]):
        print(f"\n  {date}  {title}   ({len(items)} files)")
        for pos, f in sorted(items):
            print(f"      {pos:>3}  {f[:66]}")
    if unmatched:
        print(f"\n  UNMATCHED ({len(unmatched)}) — left alone, never guessed:")
        for f in unmatched:
            print(f"      {f[:70]}")

    out = f"/storage/tmp/split-{norm(artist_dir)}-{norm(album_dir)}.json"
    json.dump({"artist": artist_dir, "folder": album_dir,
               "assign": {f"{t}|{d}": [[p, f] for p, f in v]
                          for (t, d), v in assign.items()},
               "unmatched": unmatched}, open(out, "w"), indent=1)
    print(f"\nproposal written to {out} — nothing has been modified")

if __name__ == "__main__":
    main()
