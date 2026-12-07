## 1. Gallery workload

- [x] 1.1 Add Docent Deployment, Service, and persistent claim with pinned image and health checks.
- [x] 1.2 Add Argo CD application and Tailscale-only ingress with LAN and Funnel disabled.
- [x] 1.3 Validate manifests and OpenSpec change; review the complete diff.
- [x] 1.4 Add a private drag-and-drop upload folder for Frame artwork.
- [x] 1.5 Add an additive Kubernetes CronJob that syncs staged artwork into Docent every 15 minutes.
- [x] 1.6 Raise the single-node pod limit enough to schedule Docent, tailnet ingress, and the sync Job.

## 2. Frame connection and artwork

- [ ] 2.1 Verify Docent can connect to the Frame over port 8002 and persist its pairing token.
- [x] 2.2 Curate recognizable classic artworks from the local wallpapers collection and exclude nerdy/style content.
- [x] 2.3 Upload the curated artwork and verify it appears in the gallery.
- [ ] 2.4 Pair the reset TV with Docent and verify the initial upload plus a later no-op sync.

## 3. TV input configuration

- [x] 3.1 Confirm the Xbox and PS5 physical HDMI port mapping.
- [x] 3.2 User factory reset the TV and said it is good; no further manual picture-setting changes requested.
- [x] 3.3 User accepted the reset state; game stability and any cause of intermittent blanking remain unverified.
