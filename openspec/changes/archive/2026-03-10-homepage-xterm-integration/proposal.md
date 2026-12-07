## Why

The current homepage dashboard, while visually aligned with the design system, lacks functional depth. We are transforming it from a static monitoring tool into a functional command center by integrating a live terminal (`xterm.js`) that connects directly to the `__HOMELAB_SITE_SITE_HOST_3__` host. This aligns with the "Weyland-Yutani" industrial utility aesthetic by providing real-time access to the machine while keeping high-level diagnostics visible.

## What Changes

- **BREAKING**: Re-skin the entire homepage layout to center around a functional terminal instance.
- **NEW**: Integrate `xterm.js` and `@xterm/addon-fit` into the React application.
- **NEW**: Deploy `ttyd` as a sidecar or standalone service to provide a WebSocket-to-SSH bridge to the `__HOMELAB_SITE_SITE_HOST_3__` host.
- **MIGRATION**: Move the **Active Services** directory to a high-density area directly under the main title.
- **MIGRATION**: Reposition the **Orbital View** (Planet Art) to the top right as a scaled-down mission monitor.
- **REMOVAL**: Remove non-functional "noise" components like `Radar` and `DataStream` from the main dashboard to focus on the terminal.
- **AESTHETIC**: Return to the Amber/Green phosphor palette for high-fidelity industrial feel.

## Capabilities

### New Capabilities
- `functional-terminal`: Live SSH access to the `__HOMELAB_SITE_SITE_HOST_3__` host embedded directly in the web dashboard.
- `command-center-layout`: A restructured, high-density layout optimized for terminal usage and diagnostic monitoring.

### Modified Capabilities
- `homepage-application`: Restructured requirements for layout hierarchy and component positioning.

## Impact

- **`apps/homepage`**: Significant rewrite of `App.tsx` and integration of terminal libraries.
- **`apps/homepage/k8s`**: Deployment updates to include `ttyd` and configure terminal access.
- **`apps/lib/ui-components`**: Ensuring components are optimized for high-density terminal layouts.
