## ADDED Requirements

### Requirement: Private persistent Frame gallery
The homelab SHALL run the Frame gallery as a single-replica workload with persistent state and a Tailscale ingress. The service SHALL not be exposed through the LAN gateway or Tailscale Funnel.

#### Scenario: Owner opens the gallery
- **WHEN** an authorized tailnet device opens `https://docent.__HOMELAB_SITE_TAILNET_DOMAIN_2__`
- **THEN** the drag-and-drop gallery loads and can manage the Frame's artwork

#### Scenario: Public or LAN access is unavailable
- **WHEN** a device outside the tailnet requests the gallery
- **THEN** the request is not routed to the application

#### Scenario: App restarts
- **WHEN** the Docent pod is recreated
- **THEN** its TV token, artwork metadata, and cache remain on persistent storage

### Requirement: Frame connection
Docent SHALL connect to the Frame at `__HOMELAB_SITE_LAN_ADDRESS_10__` over the secure WebSocket endpoint on port 8002 and persist its pairing token.

#### Scenario: First connection
- **WHEN** Docent connects for the first time
- **THEN** it can use the TV's saved authorization token or request one-time TV approval and then persist the token

### Requirement: Curated initial artwork
The initial Frame gallery SHALL include only selected classic, identifiable artworks from the local wallpapers collection. It SHALL exclude anime, games, memes, pixel art, and images labeled as an artist's “style” or generic classical painting.

#### Scenario: Curated collection review
- **WHEN** the initial artwork selection is prepared
- **THEN** each selected file has a recognizable artwork or artist attribution, and no excluded category is included

### Requirement: Private staged artwork sync
The homelab SHALL provide a tailnet-only drag-and-drop staging folder and a Kubernetes CronJob that uploads new or changed JPEG and PNG files to Docent every 15 minutes. The sync SHALL compare file hashes with the live Frame inventory and persistent sync metadata so unchanged artwork is not uploaded again. Removing a staged file SHALL NOT remove its copy from the Frame.

#### Scenario: Owner stages artwork
- **WHEN** an authorized tailnet device uploads a supported image to the staging page
- **THEN** the first scheduled run after the file has settled uploads it to Docent and saves its content ID and source hash

#### Scenario: Sync runs without changes
- **WHEN** the scheduled job finds staged files whose hash and content ID still match the live Frame inventory
- **THEN** it skips those files without uploading duplicate artwork

#### Scenario: Frame art was reset
- **WHEN** an image remains staged but its saved content ID is absent from the live Frame inventory
- **THEN** the sync uploads the staged image again

#### Scenario: Staged file is removed
- **WHEN** an owner deletes a file from the staging page
- **THEN** the sync leaves the previously uploaded copy on the Frame
