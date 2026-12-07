## ADDED Requirements

### Requirement: No floating image tags in production manifests
All Kubernetes workload manifests SHALL use explicit, pinned image tags (no `latest`, `release`, or channel-tracking tags). Floating tags are only acceptable if the image has no versioned release (e.g., single-version projects).

#### Scenario: Image update is intentional
- **WHEN** an image tag is updated in a manifest
- **THEN** the change is an explicit version bump, reviewable in git diff

### Requirement: Pinned versions match version audit
All manifests SHALL use the versions determined by the version audit in design.md.

#### Scenario: Redis pinned
- **WHEN** the redis Deployment is applied
- **THEN** the image is `redis:7.4.8-alpine`

#### Scenario: Uptime Kuma pinned
- **WHEN** the uptime-kuma Deployment is applied
- **THEN** the image is `louislam/uptime-kuma:2.2.1`

#### Scenario: Navidrome pinned
- **WHEN** the navidrome Deployment is applied
- **THEN** the image is `deluan/navidrome:0.61.1`

#### Scenario: slskd pinned
- **WHEN** the slskd Deployment is applied
- **THEN** the image is `slskd/slskd:0.24.5`

#### Scenario: Immich server pinned
- **WHEN** the immich-server Deployment is applied
- **THEN** the image is `ghcr.io/immich-app/immich-server:v2.6.3`

#### Scenario: Immich ML pinned
- **WHEN** the immich-machine-learning Deployment is applied
- **THEN** the image is `ghcr.io/immich-app/immich-machine-learning:v2.6.3`

#### Scenario: Immich postgres updated and pinned
- **WHEN** the immich-postgres Deployment is applied
- **THEN** the image is `ghcr.io/immich-app/postgres:14-vectorchord0.5.3-pgvector0.8.1`

#### Scenario: Calibre Web pinned
- **WHEN** the calibre-web Deployment is applied
- **THEN** the image is `crocodilestick/calibre-web-automated:v4.0.6`

#### Scenario: qBittorrent Helm chart updated
- **WHEN** the qbittorrent kustomization is applied
- **THEN** the Helm chart version is `14.4.0`
