## Context

Docent is an MIT-licensed FastAPI application designed for Samsung Frame TVs. Its UI supports drag-and-drop uploads and collections. The current upstream image serves destructive gallery and TV-control endpoints without application authentication, so it must only be reachable through the authenticated, private Tailscale ingress. The homelab tailnet ACL currently permits the owner's devices, while Funnel is not granted to the Kubernetes operator.

The TV is a 2022 65-inch Frame at `__HOMELAB_SITE_LAN_ADDRESS_10__`. The secure TV WebSocket port is 8002. The app stores its pairing token, artwork metadata, and cache in `DOCENT_DATA_DIR`.

The current HDMI map is HDMI 1: PS3, HDMI 2: PS5, HDMI 3: empty, and HDMI 4: Xbox Series X. Samsung specifies HDMI 4 as the sole FRL 4K/120 Hz port on this model; VRR and ALLM are available on all four ports, and HDMI 3 provides eARC.

The local wallpapers repository has a `frame-art-curated/` folder containing symlinks to 44 selected candidate images. It does not duplicate or modify the source images. Copyparty provides a private, tailnet-only drag-and-drop upload folder in the homelab. A Kubernetes CronJob scans that folder every 15 minutes and uploads new or changed JPEG/PNG files to Docent. It compares SHA-256 metadata with the live Frame artwork list so unchanged files are not re-uploaded, and it records the upload state on Docent's persistent volume and in Docent metadata. Deleting a staged file does not delete artwork from the TV. Source filenames include artist and title labels; generic and style-labeled images are excluded.

## Decisions

- Pin the container by the OCI index digest observed for the upstream image when this change was prepared. This avoids floating `latest` behavior.
- Store Docent state on a `zfs-path` PVC so app restarts preserve the TV token, gallery metadata, and cache.
- Publish the app with the existing service-ingress Helm chart, setting `lan: false` and `funnel: false`. This keeps the service reachable only through the tailnet.
- Use the Frame's secure WebSocket port 8002 and persist its client token on the PVC.
- Keep autosync in Kubernetes. The private Copyparty upload volume is the supported ingress for new artwork; it avoids exposing or mounting the workstation's wallpapers repository in the cluster.
- Autosync is additive: new or changed files upload to the Frame, while local deletion never removes TV artwork. A changed file with the same name is uploaded as a new item so older TV artwork remains recoverable.
- Curate artwork from source filenames that identify established artists and named works. Exclude names containing `style`, generic classical-painting names, contemporary fantasy/game art, anime, memes, and pixel art. Review the gallery preview and attribution for ambiguous works before upload.

## Risks

- The first Docent connection may request authorization on the TV. The TV's Device Connect Manager must allow the pairing once; the app persists the resulting token.
- Docent has no built-in login. Tailnet membership is therefore the application access boundary; the service must not gain a LAN route or Funnel exposure.
- A GitOps merge is needed before Argo CD deploys this workload. A workstation `kubectl` context must not be used for this homelab deployment.
- The first CronJob upload waits until Docent is deployed and the factory-reset TV has authorized the app's remote connection.
