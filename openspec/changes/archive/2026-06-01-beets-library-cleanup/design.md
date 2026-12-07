## Context

The beets pipeline runs as a Kubernetes CronJob every 2 hours against 748 GB / 1,569 artist
folders. It imports from `/downloads-slskd` (MusicBrainz-autotagged) and catalogs `/music`
as-is (`-A`). Post-import it runs move, dedup, FLAC→MP3 conversion, art fetch/embed, mbsync,
and a Lidarr rescan.

Two classes of problems exist:

1. **Art embedding silently fails.** `embedart compare_threshold: 10` compares the art to be
   embedded against art already in the file; when the comparison fails (e.g. the stored JPEG
   has different dimensions than the fetched one, or is missing), beets logs "Error while
   checking art similarity; skipping" and leaves the track without art.

2. **Artist folders are fragmented.** Downloads via slskd and deemix store collaboration albums
   under combined-artist names (`21 Savage, Metro Boomin`, `21 Savage, Offset, Metro Boomin`).
   Lidarr and deemix do the same. The result is 20+ split artist directories for artists like
   21 Savage rather than one canonical folder. Similarly, some folders have year-prefixes or
   `Last, First` ordering from source metadata.

The `music-library-metadata` spec defines requirements for collab-album consolidation and
malformed-folder correction. These exist in spec but are not yet automated in the pipeline.

The `artist-tracking-policy` spec requires genre data to identify jazz artists; the beets DB
currently has minimal genre tags because no genre-population plugin is configured.

## Goals / Non-Goals

**Goals:**
- Album art embedded into every track that has art in the DB (zero silent skips from similarity check)
- All collab-album folders consolidated under the primary artist after each beets run
- Malformed artist folders (year-prefix, `Last, First`) corrected
- Various Artists buckets merged into one
- `genre` field populated from MusicBrainz / Last.fm for artist-tracking downstream
- No manual intervention required — entirely automated in the CronJob

**Non-Goals:**
- Re-autotagging the entire `/music` catalog (too disruptive to Lidarr's file tracking)
- Full MusicBrainz re-match for already-imported tracks (mbsync handles drift incrementally)
- Removing or replacing the deemix or slskd ingest pipelines

## Decisions

### D1: Disable embedart similarity check (`compare_threshold: 0`)

The similarity check was intended to prevent replacing good art with worse art. In practice it
fires on any size/format mismatch and silently drops the embed. Setting `compare_threshold: 0`
disables the comparison entirely — beets embeds whatever is in the DB. `fetchart` already
enforces a minimum resolution (`minwidth: 500`), providing the quality floor.

Alternative: `compare_threshold: 100` (always embed). Same effect; `0` is the explicit
"disable comparison" value documented by beets.

### D2: Normalization pass uses `beet modify` + `beet move` scoped by albumartist query

Rather than a separate script, the normalization runs inside the existing CronJob shell script
as an additional step after import. Queries are scoped:
- Collab collapse: `beet modify albumartist="<primary>" albumartist:<primary>,*` — sets
  albumartist for all albums where the albumartist starts with `<primary>,`
- Year-prefix: `beet modify albumartist=<corrected> albumartist:"(YEAR)*"` style regex
- Various Artists: `beet modify albumartist="Various Artists" albumartist:Various`

After all modify passes, one `beet move` re-homes changed files to their correct paths.

Alternative: A separate one-off Job per fix. Rejected — the CronJob already has all mounts
and the fixes must re-run continuously as new downloads arrive.

### D3: Artist list for primary-artist extraction is hardcoded in the ConfigMap

The collab-collapse queries reference specific artists (`21 Savage`, `Drake`, etc.) derived
from inspection of the current library. A dynamic scan (find all `X, Y`-style albumartists)
could be added later. For now, a targeted list is safer and avoids false positives on genuine
compilation titles.

### D4: `lastgenre` sources: MusicBrainz tags, then Last.fm fallback

MusicBrainz genre data is free and beets-native. Last.fm tags cover artists where MB is sparse
(hip-hop, electronic). Order: `mb` → `lastfm`. Auto: yes (runs on import and `mbsync`).
The Last.fm API key is a new secret requirement — stored in 1Password and exposed via an
existing or new `OnePasswordItem`.

Alternative: MusicBrainz only. Faster, no API key. Rejected because MB genre coverage for the
primary genre categories in this library (hip-hop, jazz) is inconsistent.

## Risks / Trade-offs

**[Risk] `beet modify` on a 748 GB library is slow** →
Queries are always scoped (never `beet modify` with no filter). Each modify pass touches only
albums matching the albumartist pattern, which is a small subset.

**[Risk] Lidarr loses track of moved files after artist folder renames** →
The existing pipeline already ends with `RescanFolders`; normalization pass must trigger an
additional rescan if any `move` was performed. Add a `beet stats` diff before/after to detect
whether moves happened, and only call Lidarr if they did.

**[Risk] False-positive collab collapse** →
A query like `albumartist:"21 Savage,*"` could theoretically match an unrelated album. Scoped
to known primary artists from the library, not a wildcard for all commas. Can be extended
incrementally.

**[Risk] Last.fm API key management** →
Requires a new 1Password item and `OnePasswordItem` CRD. Low risk; same pattern as `deemix-arl`.

## Migration Plan

1. Add `compare_threshold: 0` to the beets ConfigMap — takes effect on next CronJob run.
2. Add `lastgenre` plugin + Last.fm key config to the ConfigMap.
3. Add the Last.fm API key to 1Password (`homelab.lastfm` item, field `api_key`).
4. Create the `OnePasswordItem` CRD for the Last.fm key and mount it into the beets CronJob.
5. Add normalization pass (modify + move) to the CronJob shell script.
6. Add secondary Lidarr rescan at the end of the normalization pass.
7. Commit. ArgoCD applies the new ConfigMap and CronJob; runs on next scheduled tick.
8. Monitor the next run's logs for move output and Lidarr rescan confirmation.

Rollback: revert the ConfigMap/CronJob commit. No schema migration needed; beets DB changes
are additive (genre field). Folder moves are permanent but Lidarr rescans recover tracking.

## Open Questions

- Which Last.fm API tier is needed? Free Tier supports 5 req/s — adequate for background sync.
- Should the primary-artist list be driven by the existing `music-library-metadata` spec's
  "collab albums" requirement, or should we seed it from a scan of the current library?
  Current approach: seed from library scan, refine iteratively.
