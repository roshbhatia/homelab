## 1. Infrastructure (Prometheus Setup)

- [x] 1.1 Create `manifests/prometheus` directory.
- [x] 1.2 Add `kube-prometheus-stack` HelmChart to `manifests/prometheus/kustomization.yaml`.
- [x] 1.3 Add Prometheus Ingress to expose the API via Tailscale.
- [x] 1.4 Register the Prometheus application in `manifests/apps/app-prometheus.yaml`.

## 2. Layout & UI Restructuring

- [x] 2.1 Update `App.tsx` to the high-density HUD layout.
- [x] 2.2 Re-implement the metrics visualization bars from `apps/dashboard`.
- [x] 2.3 Refine the single-page hierarchy: Top (HUD), Center (Terminal), Bottom (Footer).

## 3. Real-time Data Integration

- [x] 3.1 Implement a Prometheus API client utility in `apps/homepage/src/lib/metrics.ts`.
- [x] 3.2 Add hooks to fetch CPU, Memory, and Disk usage from the cluster.
- [x] 3.3 Connect real data to the HUD visualizers.

## 4. Enhanced Functional Terminal

- [x] 4.1 Update `Terminal.tsx` to expose an `executeCommand` imperative handle using `useImperativeHandle`.
- [x] 4.2 Add "Action" buttons to the `ServiceDirectory` rows (e.g., LOGS, SHELL).
- [x] 4.3 Link action buttons to the terminal handle to automate command execution.
- [x] 4.4 Update `ttyd` sidecar in `deployment.yaml` to use `-W` (interactive write mode).

## 5. Decommissioning Dashboard

- [x] 5.1 Verify all dashboard features are successfully merged into homepage.
- [x] 5.2 Remove `apps/dashboard` and its associated Kubernetes manifests.
- [x] 5.3 Update `root` app-of-apps to remove the dashboard entry.
