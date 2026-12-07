"""Second-opinion pass over the ambiguous artists, via OpenRouter.

WHERE INFERENCE HELPS, AND WHERE IT MUST NOT

The heuristic already settles the clear cases from evidence, and those are not
sent here at all:
  - jazz            protected by the curation spec
  - engagement>=100 you demonstrably return to the artist
Sending those to a model risks it talking us out of a fact. 1,356 scrobbles is
not a matter of opinion.

What is left is the genuinely ambiguous set: artists you have never played. A
playcount cannot answer "would this person want this" — but that question is
answerable from taste, and taste is what a model can reason about. So it is given
the actual listening profile and the rules already stated out loud, and asked to
judge fit.

The verdict returned here is stored SEPARATELY from the heuristic one. Nothing
overwrites evidence silently; where the two disagree, the TUI shows both and the
human decides. Disagreement is signal, not noise.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
SYS = os.path.join(REPO, ".sysinit")
CATALOG = os.path.join(SYS, "catalog.json")
OUT = os.path.join(SYS, "judgements.json")
KEY = os.environ.get("OPENROUTER_API_KEY", "")
MODEL = os.environ.get("JUDGE_MODEL", "meta-llama/llama-3.3-70b-instruct")
BATCH = 12
MAX_TOKENS = 3000

STATED_RULES = """
- Boldy James: wants everything.
- Gucci Mane, Lil Wayne, RXKNephew, Helvetia, Sickboyrari: classics only, not everything.
- Nas: classics only, no latter-day records.
- Neil Young, Drive-By Truckers, Crowbar: keep everything.
- Smashing Pumpkins: the 90s records only, nothing modern.
- Muslimgauze: only the essential records — the discography is enormous and mostly interchangeable.
- Charli XCX: no "Number 1 Angel", no "XCX World" (unofficial).
- Coldplay: does not want any of it.
- Gabber: yes, listens to it, within reason.
- Jazz: keep everything, always.
"""

SYSTEM = """You help curate a personal music library. You are given a listener's
actual profile and a batch of artists they have NEVER played, each with a short
factual description, its real release list with worldwide playcounts, and how
much of it is on disk.

Decide, for each artist, one of:
  all     - worth the full discography
  some    - worth a specific set of releases; choose them
  discard - not worth keeping

Judge FIT WITH THIS LISTENER, not general merit. An obscure artist who matches
the profile closely can be "all"; popularity alone is a weak reason to keep
something.

DISCARD IS EXPENSIVE AND YOU HAVE BEEN OVERUSING IT. Measured against this
listener's real decisions, when the suggestion was "discard" they kept the artist
anyway 26 times out of 37 — mostly Brazilian MPB and classic rock dismissed as a
poor taste match. Keeping too much costs disk; discarding wrongly destroys a
recording that has no backup. Reserve "discard" for artists with no case at all,
and prefer "some" whenever a defensible core exists.

For "some", CHOOSE FROM THE RELEASE LIST GIVEN. Return the exact "title" strings,
never invented ones. Pick the records that define the artist, not simply the most
played — include an essential EP over a middling album, and skip live albums,
compilations and DJ mixes unless they are the notable work.

FIRST, RECONCILE IDENTITY. The description, genre and release list are fetched
from separate services keyed only by artist NAME, so they collide constantly:
distinct acts share a name and the enrichment silently describes the wrong one.
A real example from this library — searching "Burial" returns a 40-fan artist
ahead of the 66,000-fan one, and everything downstream then describes the wrong
act.

Set "identity" for each artist:
  ok        description, genre and releases plainly describe one coherent act
  mismatch  they contradict each other — e.g. the description says "Swedish death
            metal band" while the genre is Hip Hop and the releases are trap
            mixtapes, or the description is about a person who shares the name
  unsure    not enough to tell

When identity is not "ok", set verdict to "some" and leave "albums" empty. Do not
judge taste fit on evidence that may describe someone else, and never propose
discarding an artist on the strength of a description that might not be theirs.
Say what contradicts what in "identity_note".

Reply with JSON only: {"verdicts":[{"artist":..., "identity":"ok|mismatch|unsure",
"identity_note":"what contradicts what, or empty when ok",
"verdict":"all|some|discard", "confidence":"high|medium|low",
"reasoning":"one or two sentences, concrete",
"albums":["exact titles from the release list"]}]}
Use exactly the artist strings you were given."""

def call(payload, tries=4):
    body = json.dumps(payload).encode()
    for n in range(tries):
        try:
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions", data=body,
                headers={"Authorization": f"Bearer {KEY}",
                         "Content-Type": "application/json",
                         "X-Title": "music-triage"}, method="POST")
            return json.loads(urllib.request.urlopen(req, timeout=180).read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:200].decode("utf8", "replace")
            print(f"  HTTP {e.code}: {detail}", flush=True)
            if e.code in (400, 401, 403):
                return None
            time.sleep(5 * (n + 1))
        except Exception as ex:
            print(f"  {type(ex).__name__}", flush=True)
            time.sleep(5 * (n + 1))
    return None

def profile(cat):
    """The listener, described by what they actually play."""
    played = sorted([c for c in cat.values() if c["engagement"] > 0],
                    key=lambda c: -c["engagement"])[:40]
    lines = [f"  {c['artist']} ({c['engagement']} plays, {c['genre'] or 'unknown genre'})"
             for c in played]
    return "\n".join(lines)

def decided_examples(limit=30):
    """Calls already made in the TUI, as worked examples.

    Stated rules cover a dozen artists. Actual decisions cover everything and are
    the real decision function — including the places it contradicts the stated
    rules. Feeding them back means the model's later batches are informed by the
    earlier ones rather than repeating a mistake 380 times.
    """
    path = os.path.join(SYS, "decisions-tui.json")
    if not os.path.exists(path):
        return ""
    try:
        dec = json.load(open(path))
    except Exception:
        return ""
    rows = sorted(dec.values(), key=lambda d: (d.get("followed", True), d.get("artist", "")))
    out = []
    for d in rows[:limit]:
        mark = "" if d.get("followed", True) else "  <- overrode the suggestion"
        out.append(f"  {d['artist']} ({d.get('genre') or 'unknown'}) -> {d['verdict']}{mark}")
    if not out:
        return ""
    return ("\nDECISIONS THEY HAVE ALREADY MADE (their real preferences, "
            "these outrank the rules above):\n" + "\n".join(out) + "\n")

def main():
    cat = json.load(open(CATALOG))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    pending = [c for c in cat.values()
               if not c["jazz"] and c["engagement"] == 0 and c["artist"] not in done]
    pending.sort(key=lambda c: -c["gb"])
    print(f"catalog={len(cat)} already judged={len(done)} to judge={len(pending)}", flush=True)
    if not pending:
        print("JUDGE_DONE", flush=True)
        return

    prof = profile(cat)
    for i in range(0, len(pending), BATCH):
        chunk = pending[i:i + BATCH]
        rows = []
        for c in chunk:
            rels = c.get("releases") or []
            rows.append({
                "artist": c["artist"], "genre": c["genre"],
                "description": (c.get("bio") or "")[:400],
                "similar_to": c.get("similar") or [],
                "albums_on_disk": c["albums_on_disk"], "gb": c["gb"],
                "worldwide_listeners": c["listeners"],
                "releases": [{"title": x["title"], "type": x["type"], "plays": x["plays"]}
                             for x in rels[:30]]
                            or [a["title"] for a in c["album_picks"]][:8],
            })
        user = (f"LISTENER PROFILE — their most-played artists:\n{prof}\n\n"
                f"RULES THEY HAVE STATED:\n{STATED_RULES}\n"
                f"{decided_examples()}\n"
                f"ARTISTS TO JUDGE (none of these have ever been played):\n"
                f"{json.dumps(rows, ensure_ascii=False, indent=1)}")
        res = call({"model": MODEL, "temperature": 0.2, "max_tokens": MAX_TOKENS,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": SYSTEM},
                                 {"role": "user", "content": user}]})
        if not res:
            print(f"  batch {i // BATCH + 1}: failed, skipping", flush=True)
            continue
        try:
            txt = res["choices"][0]["message"]["content"]
            got = json.loads(txt).get("verdicts") or []
        except Exception as e:
            print(f"  batch {i // BATCH + 1}: unparseable ({e})", flush=True)
            continue
        by = {c["artist"]: c for c in chunk}
        for v in got:
            name = v.get("artist")
            if name not in by:
                continue
            done[name] = {
                "artist": name,
                "identity": v.get("identity") or "unsure",
                "identity_note": v.get("identity_note") or "",
                "llm_verdict": v.get("verdict"),
                "llm_confidence": v.get("confidence"),
                "llm_reasoning": v.get("reasoning"),
                "llm_albums": v.get("albums") or [],
                "heuristic_verdict": by[name]["verdict"],
                "agrees": v.get("verdict") == by[name]["verdict"],
                "model": MODEL,
            }
        json.dump(done, open(OUT, "w"), ensure_ascii=False, indent=1)
        agree = sum(1 for a in done.values() if a["agrees"])
        print(f"  [{min(i + BATCH, len(pending))}/{len(pending)}] "
              f"judged={len(done)} agreement={agree}/{len(done)}", flush=True)

    tally = {}
    for v in done.values():
        tally[v["llm_verdict"]] = tally.get(v["llm_verdict"], 0) + 1
    print(f"\n  judged {len(done)} -> {tally}", flush=True)
    print(f"  agreed with heuristic: {sum(1 for a in done.values() if a['agrees'])}", flush=True)
    print("JUDGE_DONE", flush=True)

if __name__ == "__main__":
    if not KEY:
        print("FATAL: OPENROUTER_API_KEY not set", file=sys.stderr)
        sys.exit(2)
    main()
