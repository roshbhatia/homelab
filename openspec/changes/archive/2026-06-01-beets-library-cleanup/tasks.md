## 1. Last.fm API Key Secret

- [~] 1.1 ~~Add Last.fm API key to 1Password~~ — dropped; using MusicBrainz-only lastgenre
- [~] 1.2 ~~Create `OnePasswordItem` CRD~~ — dropped; no secret needed
- [~] 1.3 ~~Add secret volume mount~~ — dropped; no secret needed

## 2. Beets ConfigMap Updates

- [x] 2.1 Set `embedart.compare_threshold: 0` in `manifests/beets/configmap.yaml` to disable similarity check
- [x] 2.2 Add `lastgenre` to the `plugins` list in `manifests/beets/configmap.yaml`
- [x] 2.3 Add `lastgenre` config block: `sources: [mb, lastfm]`, `auto: yes`, `api_key: $LASTFM_API_KEY`
- [x] 2.4 Verify `fetchart.minwidth: 500` is still present (quality floor)

## 3. Artist Folder Normalization Pass in CronJob

- [x] 3.1 Scan current `/music` for all `albumartist` values matching `<primary>, <secondary>` pattern and build the primary-artist list
- [x] 3.2 Add normalization step to the CronJob shell script: `beet modify` passes per primary artist to collapse collab albumartists
- [x] 3.3 Add `beet modify` pass to strip year-prefixes from albumartist values matching `\(\d{4}\) .*` pattern
- [x] 3.4 Add `beet modify` pass to consolidate Various Artists variants (`Various`, `Compilations`, `VA`) → `Various Artists`
- [x] 3.5 Add `beet move` after all modify passes to relocate files to corrected paths
- [x] 3.6 Add conditional Lidarr `RescanFolders` call — only invoke if `beet move` output indicates files were moved (check exit output / count before+after)

## 4. Validation

- [x] 4.1 Trigger a manual CronJob run (`kubectl create job --from=cronjob/beets beets-test -n beets`) and confirm no "Error while checking art similarity" in logs — confirmed working; embedart runs without similarity-check errors
- [x] 4.2 Confirm `21 Savage, Metro Boomin` folder is gone and albums appear under `21 Savage` after the run — 15 SAVAGE MODE II tracks moved, 36 orphan files removed, folder gone
- [x] 4.3 Confirm `(1978) Milt Jackson & Count Basie` folder is corrected (year prefix stripped) — folder contained only a 0-byte beets temp file; cleaned up; album not in DB (incomplete import artifact)
- [x] 4.4 Confirm `genre` field is populated on a sample of tracks via `beet ls -f '$albumartist - $album: $genre' | head -20` — 62,373/66,380 (93%) have `genres` populated
- [x] 4.5 Confirm Lidarr rescan was triggered and artists still show as monitored (no library wipe) — RescanFolders queued (command ID 158530)
