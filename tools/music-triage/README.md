# music-triage TUI

Terminal triage over every artist: **a**(ll) / **s**(ome) / **d**(iscard).

```bash
export LASTFM_API_KEY=$(op item get "last.fm" --vault Private --fields "API Key" --reveal)
export LASTFM_USER=$(op item get "last.fm" --vault Private --fields username --reveal)

uv run --script scripts/build_catalog.py   # evidence + heuristic verdict + album shortlist
uv run --script scripts/judge.py           # model second opinion on the ambiguous set
uv run --script tui.py            # triage (works from any directory)
```

## The heuristic

Two independent axes, because one number cannot separate the cases that matter.

| | you play it | you don't |
| --- | --- | --- |
| **notable worldwide** | all | some — keep the canon |
| **obscure** | all — niche taste, scrobbles win | discard |

- **engagement** = Last.fm scrobbles, falling back to Apple plays. Threshold 100,
  where the distribution flattens (161 artists at 50, 93 at 100, 48 at 200) against
  a library median of 21.
- **stature** = worldwide listeners. Threshold 150,000.
- **jazz** is always `all`, per the archived curation spec.

Signals tested and rejected, each having flagged an artist that is demonstrably wanted:

| signal | why it failed |
| --- | --- |
| absent from Apple export | export is a subset of the cloud library — zero Sonic Youth despite 1,356 scrobbles |
| Navidrome play counts | only 105 played items library-wide |
| date added to Lidarr | 978 artists share one bulk-import day |
| files per album | Bladee 2.0 and Miles Davis 3.8, both worse than a named delete candidate |
| MusicBrainz reissue count | ranks *Life Is Good* above *Illmatic* — measures format churn |

Albums for `some` are ranked by worldwide playcount, which puts *Illmatic* above
*It Was Written* where Deezer's streaming rank had them reversed.

## The inference pass

Only artists with **zero plays and no jazz protection** are sent to the model.
Facts are not put to a vote: an artist with 1,356 scrobbles is settled.

The model gets the listener's 40 most-played artists and the preferences stated
during curation, then judges *fit with this listener* rather than general merit.
That is the one question a playcount cannot answer.

Its verdict is stored separately and never overwrites the heuristic. Where the two
disagree the TUI shows both and sorts those cards first — a clash between an
evidence rule and a taste judgement is the only kind of card that truly needs a
human.

## Keys

| key | action |
| --- | --- |
| `⏎` | accept the suggestion |
| `a` | keep the full discography |
| `s` | keep some — the ticked releases |
| `d` | discard |
| `e` | edit the release selection |
| `b` | send to the back of the queue |
| `p` | toggle protection |
| `u` | undo |
| `q` | quit |

Inside `e`: `space` toggles, `j`/`k` or arrows move, `t` ticks all, `n` ticks
none, `r` resets to the suggestion, `⏎` confirms as `some`, `esc` cancels.

The album shortlist is the first thing on the card, because for `some` it *is*
the decision.

## Four signals, shown separately

| signal | what it knows | what it cannot |
| --- | --- | --- |
| heuristic | plays and worldwide reach | your taste |
| model | fit against your profile and stated rules | anything you have not told it |
| learned | how you have decided in this genre so far | anything before your first few cards |
| affinity | artists you kept in full that name this one as similar | whether the resemblance matters to you |

## Reconciling them

Discard requires unanimity. Any single signal arguing to keep demotes the
suggestion to `some`.

That is not a preference, it is measured. Against the first 64 real decisions the
old rule — trust the model when it disagrees — matched 21. Falling back to `some`
on disagreement matches 37. The failure was one-sided: when the old rule said
`discard`, the artist was kept anyway **26 times out of 37**, mostly Brazilian MPB
and classic rock the model dismissed as a poor taste match. Keeping too much costs
disk; discarding wrongly destroys a recording that has no backup.

`affinity` propagates only `all`, never `some`, and never chains — only decisions
made directly count as sources, so a propagated suggestion cannot become evidence
for the next artist. Two or more independent sources drive the suggestion; one is
shown but not acted on.

## Identity gate

Description, genre and releases are fetched from separate services keyed only by
artist NAME, so they collide: searching "Burial" returns a 40-fan artist ahead of
the 66,000-fan one. The model reconciles them first and flags `mismatch` when they
contradict. A flagged artist is never proposed for discard, because the evidence
may describe someone else.

The learned signal costs nothing and sharpens as you go — after ~50 cards it is
usually the best predictor available. Decisions also feed back into `judge.py`,
with the ones where you *overrode* the suggestion weighted first, since those are
where the model was wrong.

`all` records `keep_albums: "*"` rather than a list, so a full-discography artist
never later reads as a restriction. Decisions are written to
`.sysinit/decisions-tui.json` after every keypress.
