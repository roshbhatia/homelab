## ADDED Requirements

### Requirement: glance-github-graph deployed as separate service
The `haumea/glance-github-graph:latest` image SHALL be deployed as a separate Deployment and Service (`glance-github-graph`) in the `glance` namespace, with memory caching enabled (1-hour TTL).

#### Scenario: Sidecar service starts
- **WHEN** ArgoCD syncs the `glance` Application
- **THEN** a `glance-github-graph` pod in namespace `glance` reaches Running state and serves HTTP on port 8080

### Requirement: Extension widget integration
Glance SHALL reference the sidecar via `http://glance-github-graph.glance.svc.cluster.local:8080/graph/roshbhatia` as an `extension` type widget.

#### Scenario: Graph renders in Glance
- **WHEN** the GitHub page of the Glance dashboard loads
- **THEN** a GitHub contribution graph for `roshbhatia` is rendered using Catppuccin Frappe colors

### Requirement: Cache enabled
The sidecar SHALL run with `CACHE_ENABLED=true`, `CACHE_TYPE=memory`, `CACHE_DURATION_SECS=3600` to avoid GitHub rate limits.

#### Scenario: Repeated requests served from cache
- **WHEN** the same username is requested within the cache TTL
- **THEN** the sidecar returns the cached response without a new GitHub API call
