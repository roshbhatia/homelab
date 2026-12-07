## ADDED Requirements

### Requirement: Collab albums consolidate to the primary artist
The system SHALL set the `albumartist` of a collaboration album to its primary/first artist so
the album files under one artist entry, eliminating combined album-artist entries.

#### Scenario: Multi-artist album-artist collapsed
- WHEN an album's album-artist is a multi-name string (e.g. "21 Savage, Metro Boomin")
- THEN its `albumartist` becomes the primary artist ("21 Savage") and the album moves under that folder

#### Scenario: True compilation preserved
- WHEN an album is a genuine compilation with no single primary artist
- THEN its album-artist is set to "Various Artists" (not split per track)

### Requirement: Malformed artist folders are corrected
The system SHALL correct artist folders that are not artist names: albums mis-filed as artists,
year-prefixed names, and "Last, First"/lowercase casing.

#### Scenario: Album mis-filed as artist
- WHEN a top-level folder is an album string (e.g. "evilgiane - #HEAVENSGATE, VOL 1 (2024)")
- THEN it is relocated under the correct artist with the album as a child folder

#### Scenario: Casing/order normalized
- WHEN a folder is "gordon, dexter" or "bud shank & lou levy"
- THEN it is normalized to proper artist casing/order ("Dexter Gordon")

### Requirement: Single Various-Artists bucket
The system SHALL consolidate "Various Artists", "Various", and "Compilations" into one
"Various Artists" folder.

#### Scenario: VA buckets merged
- WHEN the library contains more than one Various-Artists-style folder
- THEN their albums are merged under a single "Various Artists" folder

### Requirement: Metadata changes apply safely against Lidarr
The system SHALL apply metadata/folder changes via a scoped, dry-run-first beets pass (not a
blanket autotag of `/music`) and SHALL reconcile Lidarr afterward.

#### Scenario: Dry-run before mutation
- WHEN the normalization is executed
- THEN a dry-run/preview is produced and reviewed before any file is moved or retagged

#### Scenario: Reconcile Lidarr after moves
- WHEN folders/tags change
- THEN `beet update` runs and a targeted Lidarr RescanArtist/RescanFolders reconciles file tracking
