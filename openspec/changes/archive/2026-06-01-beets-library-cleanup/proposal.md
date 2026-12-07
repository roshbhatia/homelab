## Why

The music library has grown to 1,569 artist folders / 748 GB but the beets pipeline is
not fully delivering on the quality guarantees in the `music-library-metadata` spec: collab albums
create split artist folders (`21 Savage, Metro Boomin` alongside `21 Savage`), malformed
year-prefixed folders persist (`(1978) Milt Jackson & Count Basie`), and the `embedart` step
logs "Error while checking art similarity; skipping" on the majority of tracks, meaning most
tracks have no embedded cover art.

## What Changes

- **Fix `embedart` similarity check errors** — the `compare_threshold: 10` setting causes
  beets to reject otherwise-valid art because the similarity comparison fails on already-embedded
  images. Disable or relax the check so art is embedded reliably.
- **Implement collab-album artist consolidation** — run a targeted beets `modify` + `move` pass
  to collapse `albumartist` values like `21 Savage, Metro Boomin` into their primary artist,
  then move the files under the primary-artist folder; satisfying the existing `music-library-metadata`
  requirement.
- **Implement malformed folder correction** — correct folders whose names are `(year) Artist`
  or `artist, last` style, and remove the year-prefix or reorder to proper casing/order.
- **Consolidate Various Artists buckets** — merge `Various`, `Compilations`, etc. into a single
  `Various Artists` folder.
- **Reconcile Lidarr after moves** — trigger a targeted Lidarr `RescanFolders` after any
  move/rename pass.
- **Add `lastgenre` plugin** — populate `genre` tags from MusicBrainz/Last.fm so the
  `artist-tracking-policy` jazz-family detection has tag data to act on.

## Capabilities

### New Capabilities
- `beets-pipeline-reliability`: Reliable album art embedding — the beets embedart step SHALL
  embed cover art into all tracks that have fetchable art, with no silent skips due to
  similarity comparison failures.

### Modified Capabilities
- `music-library-metadata`: Artist folder normalization and Various Artists consolidation are
  implemented as a scheduled beets pass (not a one-off job), satisfying the existing spec
  requirements that were defined but not yet automated.

## Impact

- `manifests/beets/configmap.yaml` — beets `config.yaml` changes (embedart threshold, add lastgenre)
- `manifests/beets/cronjob.yaml` — add normalization pass (steps 2–3 of the pipeline)
- `manifests/beets/` — no new files; modifying existing ConfigMap and CronJob
- Lidarr library — artist folder renames will move files Lidarr already tracks; Lidarr rescan
  must follow immediately so it reconciles paths
- 748 GB NFS volume — file moves are rename-only (same filesystem), no data duplication
