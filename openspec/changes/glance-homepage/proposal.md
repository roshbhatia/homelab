## Why

The existing homepage is a hand-rolled static HTML file that requires manual updates and provides no dynamic content. Replacing it with `glanceapp/glance` gives a configurable, extensible dashboard with live feeds, system monitoring, service status, and community widgets — all driven by a single `glance.yml` ConfigMap, with no code to maintain.

## What Changes

- **Remove** `manifests/homepage/` (static HTML app + ArgoCD app)
- **Add** `manifests/glance/` with Glance deployment, sidecar for `glance-github-graph`, ConfigMap, Service, Ingress at `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`
- **Update** ArgoCD app-of-apps to replace `app-homepage.yaml` with `app-glance.yaml`
- **Add** 1Password items and OnePasswordItem CRs for: Tailscale API key, WAQI air-quality API token
- **Update** `manifests/uptime-kuma/` — add a public status page at `/status/__HOMELAB_SITE_SITE_HOST_3__` for the Uptime Kuma widget (already done via DB)
- **Pin** all `latest`/`release` image tags to explicit versions (version audit finding)
- **Update** qBittorrent Helm chart `14.2.1` → `14.4.0` (only chart needing a bump)
- **Update** `manifests/immich/postgres.yaml` image tag to new format `14-vectorchord0.5.3-pgvector0.8.1`

## Capabilities

### New Capabilities

- `glance-dashboard`: Full Glance dashboard deployment — multi-page layout (Home, Feed, System, GitHub), Catppuccin Frappe theme, all widgets configured via ConfigMap
- `glance-github-graph`: Sidecar service (`haumea/glance-github-graph`) enabling GitHub contribution graph extension widget
- `version-pinning`: All homelab service images pinned to explicit stable versions instead of `latest`/`release` floating tags

### Modified Capabilities

- `homepage`: Replaced by `glance-dashboard`; __HOMELAB_SITE_SITE_HOST_1__ ASCII art preserved as a custom HTML widget on the Home page

## Impact

- `manifests/homepage/` — deleted
- `manifests/glance/` — new directory: `configmap.yaml`, `deployment.yaml`, `service.yaml`, `ingress.yaml`
- `manifests/apps/app-homepage.yaml` — replaced by `app-glance.yaml`
- `manifests/immich/postgres.yaml` — image tag update
- `manifests/redis/redis.yaml` — image tag pin
- `manifests/uptime-kuma/deployment.yaml` — image tag pin
- `manifests/navidrome/deployment.yaml` — image tag pin
- `manifests/slskd/deployment.yaml` — image tag pin
- `manifests/lidarr/kustomization.yaml` — no change (already latest)
- `manifests/qbittorrent/kustomization.yaml` — chart version bump
- New 1Password items: `homelab.tailscale.api-key` (already exists), `homelab.waqi`
- New k8s Secrets via OnePasswordItem: `glance-tailscale-secret`, `glance-waqi-secret` in `glance` namespace
