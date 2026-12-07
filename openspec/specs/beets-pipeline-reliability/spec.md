# beets-pipeline-reliability Specification

## Purpose
TBD - created by archiving change beets-library-cleanup. Update Purpose after archive.
## Requirements
### Requirement: Album art embedded into every track with fetchable art
The system SHALL embed cover art into every track whose albumartist/album has art available
in the beets DB, with no silent skips caused by the similarity comparison check.

#### Scenario: Art embedded despite size mismatch
- **WHEN** the existing embedded art dimensions differ from the art being embedded
- **THEN** beets embeds the new art without emitting "Error while checking art similarity; skipping"

#### Scenario: Art embedded on first import
- **WHEN** a track is imported with no embedded art but beets fetches art via `fetchart`
- **THEN** `embedart` writes the fetched art into the file's ID3/FLAC tags

#### Scenario: Art quality floor enforced by fetchart
- **WHEN** `fetchart` retrieves candidate art
- **THEN** only art at or above `minwidth: 500` pixels is stored in the DB

### Requirement: Genre tags populated from MusicBrainz and Last.fm
The system SHALL populate the `genre` field on imported tracks using the `lastgenre` plugin,
sourcing data from MusicBrainz first, then Last.fm as a fallback.

#### Scenario: Genre written on import
- **WHEN** a track is imported and MusicBrainz or Last.fm has genre data for the artist/album
- **THEN** the track's `genre` field is set to the canonical genre string

#### Scenario: Existing genre not overwritten with empty
- **WHEN** neither MusicBrainz nor Last.fm returns genre data for a track
- **THEN** the track's existing `genre` field is left unchanged (not blanked)

### Requirement: Last.fm API key injected via Kubernetes secret
The system SHALL read the Last.fm API key from a mounted Kubernetes secret (sourced from
1Password), not from a hardcoded value in the ConfigMap.

#### Scenario: Secret mounted at runtime
- **WHEN** the beets CronJob pod starts
- **THEN** the Last.fm API key is available at `/lastfm-secret/api_key` and the beets
  config references it via the `LASTFM_API_KEY` environment variable

#### Scenario: Missing key degrades gracefully
- **WHEN** the secret is missing or the key is empty
- **THEN** `lastgenre` falls back to MusicBrainz-only mode and the job continues

