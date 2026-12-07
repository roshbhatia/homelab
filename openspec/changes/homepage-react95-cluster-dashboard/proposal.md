## Why

Your current homepage is a static portal with ASCII art—it lacks real-time cluster visibility. As your homelab grows with k3s, ArgoCD, and Glances monitoring, you need a single-pane dashboard that gives you comprehensive cluster management at a glance. React95 provides the perfect retro aesthetic to honor your original design while creating a delightful, interactive management interface. This transforms your homepage from a landing page into your primary cluster operations interface.

## What Changes

- **Phase 1**: Rewrite homepage with React95 components, preserving dark theme and ASCII art, making it a functional UI foundation
- **Phase 2**: Integrate ArgoCD REST API for GitOps visibility and management (sync status, force sync, resource-level ops, logs, diffs, tree view)
- **Phase 3**: Integrate Glances REST API for cluster/host metrics and process monitoring
- **Phase 4**: Compose these views into a cohesive, delightful native application—thoughtfully designed with component gallery patterns, consistent visual hierarchy, and user-centric interactions

## Capabilities

### New Capabilities
- `react95-theme`: Retro React95-based UI framework with dark theme, maintaining original ASCII art aesthetic
- `argocd-cluster-sync`: ArgoCD integration for application synchronization (manual sync, force sync, resource-level operations)
- `argocd-app-visibility`: ArgoCD integration showing application status, sync state, health, and diff visualization
- `argocd-resource-tree`: ArgoCD tree view showing resource hierarchy and relationships
- `argocd-logs-viewer`: Real-time log streaming from ArgoCD applications
- `glances-cluster-metrics`: System-level metrics (CPU, memory, disk, network) from Glances API
- `glances-process-monitoring`: Process and service monitoring with details from Glances API
- `cluster-dashboard-layout`: Unified dashboard layout composing all monitoring views into a cohesive interface

### Modified Capabilities
<!-- None at this stage; this is a new feature set, not modifying existing specs -->

## Impact

- **Frontend**: New React + React95 + TypeScript codebase (replaces or augments existing homepage)
- **APIs**: Requires ArgoCD REST API access (standard on existing deployment) and Glances REST API access (needs configuration validation)
- **Dependencies**: React, React95, axios or fetch for API calls, potential charting library for metrics visualization
- **Deployment**: Frontend served alongside existing services, likely via existing ingress/Tailscale setup
- **UX**: Users gain interactive cluster management replacing manual CLI workflows and separate monitoring tools
