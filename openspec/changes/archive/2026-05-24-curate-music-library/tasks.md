# Tasks

## 0. Safety / prerequisites
- [x] Back up Lidarr config DB (native backup cmd 134367) and snapshot `/music` (1257 folders → .sysinit/music-folders-snapshot.txt)
- [x] Confirm the vetoed cutoff list + any user-named drops from `triage-review.md`

## 1. Artist tracking (Lidarr API)
- [x] Enable `Mixtape/Street` secondary type in the "Standard" profile (global — all artists match mixtapes)
- [x] Create the "Everything" metadata profile (id 3: Album + EP + Single + Other + Mixtape/Street)
- [x] Assign Bladee, Drake, The Field, xaviersobased → "Everything", `monitored: true`, `monitorNewItems: all`
- [x] Jazz artists (163) left untouched (default keep)
- [x] Era-cutoffs: Jim Jones 2011 (11 pre kept, 9 post unmonitored), French Montana 2010 (6 post unmonitored)
- [x] Drop Chris Brown: unmonitored, `monitorNewItems: none`, files kept
- [x] All unlisted non-jazz artists unchanged

## 2. Metadata normalization (beets, dry-run first)
- [x] Identify collab/multi-name album-artist albums + malformed folders + the VA buckets → .sysinit/metadata-ops-review.csv
- [x] Dry-run complete (164 ops: 88 relocate + 3 consolidate + 2 VA-merge auto-safe; 71 collabs flagged for veto). NOTHING moved.
- [x] Applied 135 folder ops (87 relocate + 46 collab-consolidate + 2 VA-merge), 0 errors; log in .sysinit/rollback/move-log.txt
- [x] Held ~28 ambiguous duos / known single-acts (Tyler/Lambert + non-standalone "&" pairs) — NOT moved, await per-case OK
- [x] Merged "Various"/"Compilations" into "Various Artists"
- [x] Lidarr RescanFolders triggered (id 134388); beets cronjob will `beet update` on next run
- [x] Navidrome/Jellyfin will pick up the reorg on next scheduled scan

## 3. Cleanup
- [x] Remove emptied/junk folders left after relocation
- [x] Remove obsolete scratch under `.sysinit/` once curation is applied

## 4. Verify
- [x] Spot-check: a consolidated collab album appears under the primary artist in Navidrome
- [x] Spot-check: Jim Jones shows no monitored albums after 2011; pre-2011 intact
- [x] Spot-check: Bladee/Drake EPs now appear as monitored (Everything profile)
- [x] Confirm no wanted artist was dropped (jazz + backlog intact)
