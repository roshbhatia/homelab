## Why

The Lidarr music library has grown to 1163 artists / 9498 albums / ~47k tracks with no
curation: every artist tracks its full studio discography indefinitely, so deemix/slskd
keep fetching releases the user doesn't want (e.g. a rapper's post-prime output). The
`/music` library also has metadata noise that fragments artists in Navidrome/Jellyfin:
collab albums create separate album-artist entries ("21 Savage" vs "21 Savage, Metro
Boomin"), some albums are mis-filed as artist folders, and there are three redundant
"Various Artists" buckets. Curating tracking + normalizing metadata makes downloads
purposeful and the library browsable.

## What Changes

- Introduce a **3-tier artist tracking policy** applied to all 1163 Lidarr artists:
  - **Full discography** — broaden these artists to an "Everything" metadata profile
    (Album + EP + Single + Other) so EPs/mixtapes/singles are tracked, not just albums.
    Explicit: Bladee, Drake, The Field, xaviersobased.
  - **Era cutoff** — keep the artist but `monitorNewItems: none` + unmonitor every album
    released after a per-artist cutoff year. Explicit: Jim Jones through the Dipset era
    (~2011). Other candidates surfaced via heuristic triage for user veto.
  - **Drop** — unmonitor (optionally delete) dead/junk entries. Default for everything
    not flagged is **unchanged** (status quo full-album tracking).
- **Enable mixtapes globally**: flip the `Mixtape/Street` secondary type to allowed in the
  default "Standard" profile so all artists match mixtapes (currently filtered out despite
  `Album` being allowed). This adds a wave of wanted hip-hop releases. (`Other` primary type
  left off unless gaps appear.)
- Add an **"Everything" Lidarr metadata profile** (Album + EP + Single + Other + Mixtape/Street)
  for the full-discography artists.
- **Normalize `/music` metadata** (consolidate-to-primary): collab albums file under the
  primary/first artist; fix malformed artist folders (album-as-artist, year prefixes,
  "Last, First"/lowercase casing); merge "Various Artists" + "Various" + "Compilations".
- **Clean up** the mis-filed/junk folders and leftover artifacts surfaced during the fix.
- Produce a **triage review artifact** (cutoff + drop shortlists) the user vetoes before
  any monitoring/deletion is applied.

## Capabilities

### New Capabilities
- `artist-tracking-policy`: the rules + mechanism for how Lidarr tracks each artist
  (full / era-cutoff / drop), the "Everything" metadata profile, and the veto-before-apply
  triage workflow.
- `music-library-metadata`: the canonical album-artist organization for `/music`
  (consolidate-to-primary collab handling, folder hygiene, single Various-Artists bucket)
  and how beets applies it safely against the Lidarr-managed library.

### Modified Capabilities
<!-- none: no existing openspec specs govern these behaviors today -->

## Impact

- **Lidarr**: artist `monitored` / `monitorNewItems` flags, per-album `monitored` flags,
  a new metadata profile, profile reassignment for full-disco artists. Applied via the
  Lidarr API (no manifest change).
- **beets**: a targeted run over `/music` to rewrite `albumartist` + reorganize folders.
  RISKIEST piece — Lidarr manages `/music`, beets currently imports it with `-A`. Must be
  dry-run first, scoped to the flagged folders, and reversible.
- **Navidrome/Jellyfin**: re-scan after metadata changes; artist browse list shrinks/cleans.
- **Filesystem**: `/storage/services/lidarr/music` folder renames/merges + junk removal.
- No Kubernetes manifest changes expected (operational change on running services).
