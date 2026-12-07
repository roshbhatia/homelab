## Context

The current homepage is a static `index.html` served by nginx — it renders a hardcoded list of services with a JS health-ping loop. It has no feeds, no system telemetry, and updating the service list requires a code change.

`glanceapp/glance` (v0.8.4) is a single-binary Go dashboard that reads a `glance.yml` config at startup (with hot reload). It supports built-in widgets (bookmarks, hacker-news, lobsters, monitor, weather, iframe, RSS) and community-contributed `custom-api` widgets (inline YAML templates). Extension widgets require a sidecar HTTP service.

Key constraints:
- All ingress is via Tailscale operator (no public exposure)
- Secrets come from 1Password via OnePasswordItem CRs
- Storage is hostPath; no PVCs needed (Glance is stateless)
- `glance-github-graph` is the only widget requiring a sidecar — it's a lightweight Go service (`haumea/glance-github-graph:latest`)

## Goals / Non-Goals

**Goals:**
- Replace static homepage with Glance at `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`
- Catppuccin Frappe theme throughout
- Multi-page layout so no single page is overwhelming
- Preserve __HOMELAB_SITE_SITE_HOST_1__ ASCII art as a custom HTML widget
- Wire all widgets that have needed API keys via k8s secrets → env vars
- Pin all floating image tags to explicit stable versions

**Non-Goals:**
- Authentication on the Glance dashboard (Tailscale handles access control)
- Speedtest Tracker widget (requires a separate long-running speedtest service — deferred)
- Replacing Glances system monitor (still deployed; Glance will iframe it)

## Decisions

### Page Structure (4 pages)

```
┌─────────────────────────────────────────────────────┐
│                   GLANCE PAGES                      │
├─────────────┬───────────────┬──────────┬────────────┤
│    HOME     │     FEED      │  SYSTEM  │   GITHUB   │
├─────────────┼───────────────┼──────────┼────────────┤
│ ASCII art   │ Hacker News   │ Glances  │ GitHub     │
│ Bookmarks   │ Lobsters      │  iframe  │ contrib    │
│ Uptime Kuma │ Trending      │ Air      │ graph      │
│ Tailscale   │  Bluesky      │ Quality  │            │
│ devices     │ Trending      │ Weather  │ NBA Scores │
│             │  Mastodon     │ 7-day    │ (fun)      │
│             │ XKCD          │          │            │
└─────────────┴───────────────┴──────────┴────────────┘
```

**Why 4 pages:** Home stays actionable (links + status), Feed is read-only content, System is monitoring, GitHub is personal dev context. Keeps each page focused.

### Catppuccin Frappe Theme

```yaml
theme:
  background-color: 229 19 23      # #303446 base
  primary-color: 277 59 76         # #ca9ee6 mauve
  positive-color: 96 44 68         # #a6d189 green
  negative-color: 359 68 71        # #e78284 red
  contrast-multiplier: 1.2
```

### Widget Inventory

| Widget | Type | Credentials | Page |
|--------|------|-------------|------|
| __HOMELAB_SITE_SITE_HOST_1__ ASCII | `custom-api` (static HTML) | none | Home |
| Bookmarks (all services) | `bookmarks` | none | Home |
| Uptime Kuma status | `custom-api` | UK status page slug | Home |
| Tailscale devices | `custom-api` | `TAILSCALE_API_KEY` | Home |
| Hacker News | `hacker-news` | none | Feed |
| Lobsters | `lobsters` | none | Feed |
| Trending Bluesky | `custom-api` | none (public) | Feed |
| Trending Mastodon | `custom-api` | none (public) | Feed |
| XKCD | `custom-api` | none (public) | Feed |
| Air Quality | `custom-api` | `WAQI_TOKEN` + coords | System |
| Weather 7-day | `custom-api` or `weather` | coords only | System |
| Glances iframe | `iframe` | none | System |
| GitHub graph | `extension` (sidecar) | none (public API) | GitHub |
| NBA Scores | `custom-api` | none (ESPN public) | GitHub |

### glance-github-graph as sidecar vs separate Deployment

**Decision: separate Deployment in same namespace**, service name `glance-github-graph`, port 8080. The extension widget URL is `http://glance-github-graph.glance.svc.cluster.local:8080/graph/roshbhatia`.

**Why not sidecar:** Separate deployment makes it independently restartable and keeps the Glance pod spec clean. The two services communicate over cluster DNS, not localhost.

### Secret Strategy

Two new 1Password items needed:
- `homelab.tailscale.api-key` — already exists in vault; create OnePasswordItem CR `glance-tailscale-secret` in `glance` namespace → key `password`
- `homelab.waqi` — needs to be created with the WAQI token; OnePasswordItem CR `glance-waqi-secret` → key `token`

Glance reads secrets as env vars injected via `secretKeyRef`.

### ConfigMap for glance.yml

The entire `glance.yml` goes into a ConfigMap (`glance-config`), mounted at `/app/config/glance.yml`. Glance hot-reloads on file change, so ArgoCD config updates take effect without pod restart.

### Image Version Pinning

| Service | Old | New |
|---------|-----|-----|
| `redis` | `7-alpine` | `7.4.8-alpine` |
| `louislam/uptime-kuma` | `latest` | `2.2.1` |
| `deluan/navidrome` | `latest` | `0.61.1` |
| `slskd/slskd` | `latest` | `0.24.5` |
| `ghcr.io/immich-app/immich-server` | `release` | `v2.6.3` |
| `ghcr.io/immich-app/immich-machine-learning` | `release` | `v2.6.3` |
| `ghcr.io/immich-app/postgres` | `14-vectorchord0.4.3-pgvectors0.2.0` | `14-vectorchord0.5.3-pgvector0.8.1` |
| `crocodilestick/calibre-web-automated` | `latest` | `v4.0.6` |
| `akhilrex/podgrab` | `latest` | `1.0.0` |
| `nicolargo/glances` | `latest-full` | `4.5.3-full` |
| qBittorrent Helm chart | `14.2.1` | `14.4.0` |

## Risks / Trade-offs

- **Uptime Kuma widget requires a public status page slug** — created `__HOMELAB_SITE_SITE_HOST_3__` slug in DB directly; if monitors aren't picked up by UK after restart, the widget shows empty. Mitigation: verify via web UI after deployment.
- **WAQI token needed for air quality** — user must create a free token at aqicn.org and store it in 1Password as `homelab.waqi`. The widget is skipped if env var is absent. Mitigation: widget gracefully errors rather than crashing Glance.
- **glance-github-graph queries GitHub public API** — rate-limited at 60 req/hr for unauthenticated. The sidecar has a 1-hour memory cache (`CACHE_ENABLED=true`), which is sufficient.
- **Immich postgres tag format changed** — `pgvectors` → `pgvector` in the new tag. This is an in-place upgrade; Recreate strategy ensures clean swap. Mitigation: verify pod starts cleanly before declaring done.
- **Hot reload vs restart** — Glance hot-reloads config, but the glance-github-graph sidecar does not track config. Any param changes to the extension widget require a Glance pod restart.

## Migration Plan

1. Create `manifests/glance/` (configmap, glance deployment, github-graph deployment, service, ingress)
2. Create OnePasswordItem CRs for `glance-tailscale-secret` and `glance-waqi-secret`
3. Create `manifests/apps/app-glance.yaml`, delete `manifests/apps/app-homepage.yaml`
4. Apply version pin updates to all affected manifests
5. Update qBittorrent kustomization chart version
6. Push to main — ArgoCD auto-syncs: homepage app pruned, glance app created
7. Verify `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__` loads, all 4 pages render, widgets populate
8. Update Uptime Kuma monitors list: add `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`, remove old homepage

**Rollback:** Re-add `app-homepage.yaml`, remove `app-glance.yaml`. The static homepage has no external state.

## Open Questions

- What city/coordinates for weather and air quality? (need lat/lon from user)
- WAQI token: user needs to generate one at aqicn.org/data-platform/token/
- Should the Tailscale API key be a new one (scoped read-only to devices) or reuse `homelab.tailscale.api-key`?
