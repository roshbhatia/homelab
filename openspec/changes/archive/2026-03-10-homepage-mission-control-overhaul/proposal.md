## Why

The current `homepage` and `dashboard` applications are fragmented, with visual polish in the former and data utility in the latter. To achieve a true "Weyland-Yutani" style Mission Control, we need a unified interface that combines high-fidelity terminal access (`ttyd`/`xterm.js`) with real-time cluster monitoring (Prometheus) and contextual command injection.

## What Changes

- **DECOMMISSION**: Retire the standalone `apps/dashboard` and migrate its core monitoring logic into `apps/homepage`.
- **UPGRADE**: Enhance the `homepage` layout to a high-density "Command Center" HUD.
- **NEW**: Deploy `kube-prometheus-stack` to the cluster to provide real system metrics.
- **NEW**: Integrate Prometheus API into the homepage to populate high-density visualizers (CPU/MEM/DSK bars).
- **ENHANCEMENT**: Upgrade the terminal to support "Contextual Injection" (e.g., clicking a service automatically triggers a log stream in the terminal).
- **ENHANCEMENT**: Enable full interactive write mode (`-W`) in the `ttyd` sidecar.

## Capabilities

### New Capabilities
- `cluster-metrics-api`: Integration with Prometheus to fetch and display real-time cluster health.
- `contextual-command-terminal`: A terminal that reacts to UI interactions (service clicks) to automate common tasks (logs, exec).
- `unified-mission-control`: The high-density HUD layout merging monitoring and execution.

### Modified Capabilities
- `functional-terminal`: Upgraded to support full write-mode and command injection.
- `homepage-application`: Restructured to support integrated metrics and high-density HUD.

## Impact

- **`apps/homepage`**: Becomes the primary management interface for the entire homelab.
- **`manifests/`**: New Prometheus stack manifests and updated homepage deployment.
- **`apps/dashboard`**: Deleted after successful migration.
