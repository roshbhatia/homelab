# Artist tracking triage — REVIEW & VETO before apply

Default for any artist not listed below = **keep tracking as-is (full albums, status quo).**
Era-cutoffs are **reversible & non-deleting** (they only stop fetching albums released after
the year). Drops are the only destructive action — so drops are **user-named only**, never guessed.

## A. FULL discography — broaden to "Everything" profile (Album+EP+Single+Other)
Explicit user calls (mixtapes/EPs/singles currently excluded by the albums-only profile):
- **Bladee**
- **Drake**
- **The Field**
- **xaviersobased**

## B. JAZZ → full, protected (163 artists, genre-based, never cut/dropped)
All artists with a jazz/bebop/bop/swing/big-band genre are kept in full. Examples:
Archie Shepp, Art Pepper, Ahmad Jamal, Albert Ayler, Andrew Hill, Art Blakey, Ben Webster,
Benny Golson, … (full set: 163). The 428 "0 downloaded tracks" artists are the **download
backlog**, not drop candidates — many are these jazz greats still being fetched.

## C. ERA-CUTOFF (reversible — only stops fetching albums after the year)
| Artist | Cutoff year | Rationale |
|---|---|---|
| **Jim Jones** | 2011 | Dipset era only; drop post-"fell off" output |
| **French Montana** | 2010 | Coke Wave / Max B era only. NOTE: Lidarr only holds his 2013+ albums, so this effectively unmonitors all his current albums; the Coke Wave mixtapes aren't in Lidarr and would need a manual add |

Decided full (no cutoff): **Ye / Kanye West — keep everything.**

### Candidate pool for MORE cutoffs (active long-career non-jazz rap; name the year if wanted)
RXKNephew, Boldy James, Mach-Hommy, Conway, Roc Marciano, Benny the Butcher, Action Bronson,
Juicy J, 311, Raekwon, Mobb Deep, Larry June, Rome Streetz … (full list in the audit CSV).
Not cut — most underground/Griselda artists are wanted in full.

## D. DROP entirely (DESTRUCTIVE)
- **Chris Brown** — drop entirely (unmonitor; delete files on confirmation).

## AUDIT FILE (source of truth for apply)
`.sysinit/artist-curation-audit.csv` — all 1163 artists with `action` (keep / cutoff / drop /
full-everything), `cutoff_year`, genres, album/year/track stats, and reason. **Edit the
`action`/`cutoff_year` columns or delete rows to override.** Apply reads from this file.

## E. No-genre artists (272) → full default
Can't classify; left tracking as-is. (Often EP/single-only artists hidden by the albums profile.)
