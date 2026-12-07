# artist-tracking-policy Specification

## Purpose
TBD - created by archiving change curate-music-library. Update Purpose after archive.
## Requirements
### Requirement: Jazz artists tracked in full
The system SHALL keep every artist with a jazz-family genre (jazz, bebop, bop, swing,
big band, dixieland and sub-styles) monitored for its full discography and SHALL NOT
apply era-cutoffs or drops to them.

#### Scenario: Jazz artist protected from cutoff
- WHEN curation runs and an artist's Lidarr genres include a jazz-family tag
- THEN that artist remains `monitored: true` with no album unmonitored by year

#### Scenario: Zero-download jazz artist is not dropped
- WHEN a jazz artist has 0 downloaded tracks (download backlog)
- THEN it is treated as full-tracked backlog, never as a drop candidate

### Requirement: Full-discography artists use the Everything profile
The system SHALL assign explicitly-named full-discography artists a metadata profile that
allows Album, EP, Single, and Other types, so non-album releases are tracked.

#### Scenario: Named full-discography artist
- WHEN an artist is on the full-discography list (Bladee, Drake, The Field, xaviersobased)
- THEN it is monitored, `monitorNewItems: all`, and assigned the "Everything" profile

### Requirement: Era-cutoff is reversible and non-deleting
The system SHALL implement an era-cutoff by setting the artist `monitorNewItems: none` and
unmonitoring only albums released after the cutoff year. It SHALL NOT delete existing files.

#### Scenario: Apply a cutoff year
- WHEN an artist has an approved cutoff year Y (e.g. Jim Jones, 2011)
- THEN albums with release year > Y are set `monitored: false` and already-downloaded files are kept

#### Scenario: Cutoff is reversible
- WHEN a cutoff is later removed
- THEN re-monitoring the artist + post-Y albums restores full tracking with no data loss

### Requirement: Drops are explicit and never heuristic
The system SHALL only drop (unmonitor, optionally delete) artists explicitly named by the user,
and SHALL NOT infer drops from download counts, album counts, or catalog size.

#### Scenario: No auto-drop from thin/empty stats
- WHEN an artist has 0 downloaded tracks or ≤1 album
- THEN it is NOT dropped (it is backlog or a profile artifact), absent an explicit user instruction

### Requirement: Unlisted artists are unchanged
The system SHALL leave any artist not explicitly listed (full/cutoff/drop) and not jazz at its
current monitoring (status quo full-album tracking).

#### Scenario: Default keep
- WHEN an artist appears in no triage list and is not jazz
- THEN its Lidarr monitoring is unchanged by this curation

