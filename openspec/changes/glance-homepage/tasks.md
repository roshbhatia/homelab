## 1. Secrets & 1Password Setup

- [x] 1.1 Create `homelab.waqi` 1Password item in Homelab vault with field `token` (user must generate token at aqicn.org/data-platform/token/)
- [x] 1.2 Create OnePasswordItem CR `glance-tailscale-secret` in `glance` namespace referencing `homelab.tailscale.apikey`
- [x] 1.3 Create OnePasswordItem CR `glance-waqi-secret` in `glance` namespace referencing `homelab.waqi`
- [ ] 1.4 Verify both secrets are synced to the `glance` namespace by the 1Password operator

## 2. Glance ConfigMap

- [x] 2.1 Write `manifests/glance/configmap.yaml` with full `glance.yml` content — Catppuccin Frappe theme, 2 pages (Home, Feed)
- [x] 2.2 Home page: __HOMELAB_SITE_SITE_HOST_1__ ASCII art widget, bookmarks for all 12 services, Uptime Kuma widget (slug: `__HOMELAB_SITE_SITE_HOST_3__`), Tailscale devices widget, GitHub graph, Glances iframe
- [x] 2.3 Feed page: hacker-news widget, lobsters widget, trending-bluesky-news widget, trending-mastodon-links widget, xkcd widget
- [x] 2.4 Feed page: air-quality widget (WAQI), weather widget, NBA scores widget
- [x] 2.5 GitHub graph extension widget (`roshbhatia`) on Home page
- [x] 2.6 Confirm all env var references in the config use `${TAILSCALE_API_KEY}` and `${WAQI_TOKEN}` syntax

## 3. glance-github-graph Deployment

- [x] 3.1 Write `manifests/glance/github-graph-deployment.yaml` — `haumea/glance-github-graph:latest`, `CACHE_ENABLED=true`, `CACHE_TYPE=memory`, `CACHE_DURATION_SECS=3600`
- [x] 3.2 Write `manifests/glance/github-graph-service.yaml` — Service `glance-github-graph` port 8080 in namespace `glance`

## 4. Glance Deployment & Ingress

- [x] 4.1 Write `manifests/glance/deployment.yaml` — `glanceapp/glance:v0.8.4`, mount ConfigMap at `/app/config/glance.yml`, inject secrets
- [x] 4.2 Write `manifests/glance/service.yaml` — Service port 8080 in namespace `glance`
- [x] 4.3 Write `manifests/glance/ingress.yaml` — Tailscale Ingress at `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`

## 5. ArgoCD App Wiring

- [x] 5.1 Write `manifests/apps/app-glance.yaml` — ArgoCD Application, path `manifests/glance`, namespace `glance`, sync-wave `4`, `CreateNamespace=true`
- [x] 5.2 Delete `manifests/apps/app-homepage.yaml`
- [x] 5.3 homepage.__HOMELAB_SITE_TAILNET_DOMAIN_2__ decommissioned; replaced by glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__

## 6. Version Pinning

- [x] 6.1 Pin `manifests/redis/redis.yaml` image to `redis:7.4.8-alpine`
- [x] 6.2 Pin `manifests/uptime-kuma/deployment.yaml` image to `louislam/uptime-kuma:2.2.1`
- [x] 6.3 Pin `manifests/navidrome/deployment.yaml` image to `deluan/navidrome:0.61.1`
- [x] 6.4 Pin `manifests/slskd/deployment.yaml` image to `slskd/slskd:0.24.5`
- [x] 6.5 Pin `manifests/immich/server.yaml` image to `ghcr.io/immich-app/immich-server:v2.6.3`
- [x] 6.6 Pin `manifests/immich/machine-learning.yaml` image to `ghcr.io/immich-app/immich-machine-learning:v2.6.3`
- [x] 6.7 Update `manifests/immich/postgres.yaml` image to `ghcr.io/immich-app/postgres:14-vectorchord0.5.3-pgvector0.8.1`
- [x] 6.8 Pin `manifests/calibre-web/deployment.yaml` image to `crocodilestick/calibre-web-automated:v4.0.6`
- [x] 6.9 Update `manifests/qbittorrent/kustomization.yaml` Helm chart version to `14.4.0`
- [x] 6.10 Pin `manifests/glances/deployment.yaml` image to `nicolargo/glances:4.5.3-full`

## 7. Apply & Verify

- [ ] 7.1 Commit and push all changes to `main`; confirm ArgoCD syncs `glance` app and prunes `homepage` app
- [ ] 7.2 Verify `https://glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__` loads all pages with Catppuccin Frappe theme
- [ ] 7.3 Verify Tailscale devices widget shows tailnet machines
- [ ] 7.4 Verify Uptime Kuma widget shows status for `__HOMELAB_SITE_SITE_HOST_3__` status page
- [ ] 7.5 Verify GitHub contribution graph renders for `roshbhatia`
- [x] 7.6 Added `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__` monitor to Uptime Kuma via DB
- [ ] 7.7 Verify all pinned image deployments rolled out cleanly (especially immich-postgres tag change)
