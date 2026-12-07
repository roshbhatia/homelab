## Context

The current homepage is a visually polished dashboard but lacks actual machine interaction. The goal is to integrate a functional terminal while maintaining the "Weyland-Yutani" aesthetic and a high-density diagnostic layout.

## Goals / Non-Goals

**Goals:**
- Implement a functional `xterm.js` terminal in the homepage app.
- Transition the layout to a terminal-centric "Command Center".
- Return to the Amber/Green phosphor theme.
- Ensure the terminal connects securely to the `__HOMELAB_SITE_SITE_HOST_3__` host via Tailscale.

**Non-Goals:**
- We are not building a custom terminal emulator; we are using `xterm.js`.
- we are not changing the authentication model; access remains restricted via Tailscale Ingress.

## Decisions

1. **`xterm.js` + `ttyd`**: `xterm.js` will handle the rendering in the browser, while `ttyd` will act as the server-side bridge. `ttyd` is lightweight and proven for this use case.
2. **Sidecar Deployment**: `ttyd` will be deployed as a container within the homepage pod or as a separate service in the same namespace.
3. **Single-Page Terminal Hierarchy**: The terminal will occupy the majority of the lower screen real estate, while the top portion will serve as a dense "Head-Up Display" (HUD) for service status and mission art.
4. **Custom Xterm Theme**: We will skin `xterm.js` using our CSS tokens (`--primary` for text, black for background) to ensure it looks perfectly integrated.

## Risks / Trade-offs

- **Risk: SSH Security**: Passing SSH credentials or managing keys for `ttyd` access.
  - **Mitigation**: `ttyd` will be configured to automatically SSH into the `__HOMELAB_SITE_SITE_HOST_3__` host using a service account key, secured by being inside the cluster and exposed only via Tailscale Ingress.
- **Risk: Responsive Terminal**: Terminals don't always scale well on mobile.
  - **Mitigation**: Use `@xterm/addon-fit` to dynamically resize the terminal buffer to the viewport.
