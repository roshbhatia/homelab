## Why

The Frame's built-in art library is difficult to manage from a computer. A private, persistent gallery will let the household upload, organize, crop, and display its own artwork without exposing unauthenticated controls to the public internet.

## What Changes

- Add Docent as a pinned Kubernetes workload with persistent metadata and cache storage.
- Expose the gallery through the existing Tailscale ingress only. Keep Funnel and LAN gateway exposure disabled.
- Add a tailnet-only drag-and-drop staging page and a Kubernetes CronJob that uploads new or changed JPEG/PNG files to Docent every 15 minutes.
- Keep sync additive: file removal from staging does not delete artwork from the TV.
- Connect the gallery to the Frame's secure WebSocket endpoint.
- Curate an initial set of recognizable, artist-attributed classic artworks from the local wallpapers collection; omit game, anime, meme, pixel, and generic style images.

## Capabilities

### New Capabilities

- `frame-art-gallery`: Private, persistent drag-and-drop art gallery for the Samsung Frame.

## Impact

- `manifests/docent/` — new Deployment, Service, and persistent volume claim.
- `manifests/apps/app-docent.yaml` — new Argo CD application and private Tailscale ingress.
- `manifests/frame-art-import/` — private upload service, persistent staging volume, sync CronJob, and user instructions.
- `manifests/apps/app-frame-art-import.yaml` — new Argo CD application and private Tailscale ingress.
- `openspec/changes/frame-tv-art-gallery/` — this change specification.
