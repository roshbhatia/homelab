## Context

Lidarr (1163 artists / 9498 albums / ~47k tracks) feeds deemix+slskd → beets → Navidrome/Jellyfin.
No curation exists; all artists track full studio discographies forever. `/music` (Lidarr-managed)
has album-artist fragmentation, malformed folders, and 3 redundant Various-Artists buckets.
Investigation showed download-stat heuristics are unsafe (0-track artists are the backlog, incl.
jazz greats), so curation must lean on genre (jazz protected) + explicit user calls.

## Goals / Non-Goals

- **Goals**: apply explicit tracking calls; protect jazz as full; offer reversible era-cutoffs for
  veto; normalize `/music` album-artist metadata (consolidate-to-primary) + folder hygiene; clean junk.
- **Non-Goals**: auto-dropping artists by heuristic; reorganizing the whole library by MusicBrainz;
  changing the download pipeline; touching non-flagged artists' monitoring.

## Decisions

- **Year cutoff via per-album unmonitor + `monitorNewItems: none`** (Lidarr has no native cutoff).
  Alternative (delete post-cutoff albums) rejected — non-reversible and deletes owned files.
- **"Everything" metadata profile** (Album+EP+Single+Other allowed) for full-disco artists, vs the
  default "Standard" (albums only). Assigned per-artist via the API.
- **Jazz = full, genre-detected** (jazz/bebop/bop/swing/big-band). Errs toward keeping (false
  positives just mean "kept full" — safe).
- **Consolidate-to-primary for collabs** (`"A, B"` → `A`) over multi-value album-artist tags —
  simpler, no reliance on player multi-artist support, no library-wide MusicBrainz re-tag.
- **beets applies metadata changes targeted + dry-run-first**, scoped to flagged folders only, NOT a
  blanket autotag of `/music` (which would fight Lidarr's file tracking).
- **Drops are user-named only** — no heuristic.

## Risks / Trade-offs

- [beets re-tag/move fights Lidarr file tracking] → scope to flagged folders, dry-run (`-p`) and
  review first, then `beet update` + targeted Lidarr `RescanArtist` to reconcile.
- [Wrong era-cutoff guess] → reversible (re-monitor); only affects future fetches, deletes nothing.
- [Folder rename loses Navidrome play counts/favorites] → accept; or snapshot before. Low stakes.
- [Genre misclassification protects a non-jazz artist as "full"] → harmless (just keeps tracking).
- [Mass monitoring changes via API] → batch carefully, back up Lidarr DB first.

## Migration Plan

1. Back up Lidarr config DB + snapshot `/music` top-level folder list.
2. Apply tracking (explicit full + "Everything" profile; vetoed cutoffs via per-album unmonitor;
   any user-named drops).
3. Metadata: dry-run the folder/album-artist normalization; review; apply; `beet update` + rescan.
4. Cleanup junk folders. Rollback = re-monitor / restore folder names from snapshot.

## Open Questions

- Final vetoed cutoff list + any user-named drops (pending review of `triage-review.md`).
- Should dropped artists also delete their files, or just unmonitor? (Default: unmonitor only.)
