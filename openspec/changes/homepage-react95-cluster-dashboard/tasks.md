## 1. Phase 1: React95 Homepage Foundation

- [x] 1.1 Create React project structure (CRA or Vite) with TypeScript
- [x] 1.2 Install and configure React95 library with dark theme
- [x] 1.3 Create base layout component with taskbar and window container
- [x] 1.4 Integrate ASCII art into homepage (background or decorative element)
- [x] 1.5 Create window manager component (open, close, minimize, maximize, focus, drag, resize)
- [x] 1.6 Style taskbar with status indicators and app launcher buttons
- [x] 1.7 Build welcome/landing window with dashboard title and brief description
- [x] 1.8 Test responsive layout and keyboard navigation basics
- [ ] 1.9 Deploy Phase 1 to staging or local k3s (static site or Node.js server)
- [ ] 1.10 Gather initial feedback on look and feel

## 2. Phase 2: ArgoCD API Integration (COMPLETE)

- [x] 2.1 Set up HTTP proxy or ingress rules for ArgoCD API CORS/auth
- [x] 2.2 Create ArgoCD API client service with token-based authentication (localStorage)
- [x] 2.3 Implement error handling and retry logic for API calls
- [x] 2.4 Create applications list component showing name, status, sync state
- [x] 2.5 Implement status/health color-coding (green/yellow/red indicators)
- [x] 2.6 Add sort and filter functionality for application list (by name, status, sync state)
- [x] 2.7 Create application detail panel showing metadata, revision, auto-sync policy
- [x] 2.8 Implement manual sync operation (call ArgoCD API, show loading state, confirm completion)
- [x] 2.9 Implement force sync operation with confirmation dialog
- [x] 2.10 Implement hard and soft refresh operations
- [x] 2.11 Create sync status polling (10s interval) with auto-update of UI
- [x] 2.12 Add "last refreshed" timestamp to application list
- [x] 2.13 Resource tree viewer with hierarchical display
- [x] 2.14 Logs viewer with auto-refresh and search
- [x] 2.15 GitHub Actions CI/CD pipeline with docker build and push

## 3. Phase 2.5: ArgoCD Advanced Features (COMPLETE)

- [x] 3.1 Create resource tree component showing hierarchical view of application resources
- [x] 3.2 Implement tree expand/collapse with parent-child relationships
- [x] 3.3 Add resource icons and type indicators (Pod, Deployment, Service, etc.)
- [x] 3.4 Show resource health status in tree (color-coded)
- [x] 3.5 Add resource selection and detail panel
- [x] 3.6 Implement search/filter for resources by name and kind
- [x] 3.7 Resource tree integrated into Resources window
- [x] 3.8 Resource-level viewing available via tree
- [x] 3.9 Create logs viewer window for application events
- [x] 3.10 Implement log filtering and search
- [x] 3.11 Implement log search by text
- [x] 3.12 Create detailed log entry view with color-coded types
- [x] 3.13 Implement auto-refresh of logs (5s) with toggle
- [x] 3.14 Logs viewer integrated into Logs window
- [x] 3.15 All components tested and working end-to-end

## 4. Phase 3: Glances API Integration (COMPLETE)

- [x] 4.1 Verify Glances REST API access and configuration in cluster
- [x] 4.2 Create Glances API client service with availability checking
- [x] 4.3 Create metrics component for CPU display with real-time updates
- [x] 4.4 Create metrics component for memory display with usage breakdown
- [x] 4.5 Create disk usage display (per-partition, percentages, color-coded)
- [x] 4.6 Create network metrics display (throughput, sent/received)
- [x] 4.7 Implement metrics auto-refresh (5s interval) with polling
- [x] 4.8 Add threshold warnings (green <70%, yellow <85%, red >85%)
- [x] 4.9 Add "last refreshed" timestamp to metrics window
- [x] 4.10 Create process list component showing top 50 processes
- [x] 4.11 Implement process sorting by CPU, memory, name
- [x] 4.12 Create process detail with command, CPU/memory metrics
- [x] 4.13 Implement process search by name
- [x] 4.14 Implement process filtering by resource usage
- [x] 4.15 Add process summary (count and status)
- [x] 4.16 Implement auto-update of process list every 5 seconds
- [x] 4.17 Glances integration complete and tested
- [x] 4.18 Graceful error handling for unavailable Glances API

## 5. Phase 4: UX Polish and Composition

- [ ] 5.1 Design and implement cohesive color scheme across all windows
- [ ] 5.2 Ensure consistent iconography and visual language per component gallery patterns
- [ ] 5.3 Implement smooth animations for window open/close/minimize
- [ ] 5.4 Add loading spinners and progress indicators for long-running operations
- [ ] 5.5 Create success toast notifications (e.g., "Sync completed successfully")
- [ ] 5.6 Create error modal dialogs with helpful messaging and retry options
- [ ] 5.7 Implement keyboard shortcuts for power users (Ctrl+K for command palette, Alt+Tab, Alt+F4, etc.)
- [ ] 5.8 Create command palette / quick-access menu for feature discovery
- [ ] 5.9 Implement localStorage persistence for window layout (position, size, open/closed)
- [ ] 5.10 Add "Save Layout" and "Restore Layout" buttons
- [ ] 5.11 Ensure WCAG AA accessibility: focus indicators, screen reader labels, color contrast
- [ ] 5.12 Implement mobile/tablet graceful degradation (or decide mobile out-of-scope)
- [ ] 5.13 Add visual indicators for API connectivity status (online/offline in taskbar)
- [ ] 5.14 Create user-facing documentation or in-app help (tooltips, onboarding)
- [ ] 5.15 Performance optimization: debounce polls, optimize renders, lazy-load windows
- [ ] 5.16 End-to-end testing of full dashboard workflow
- [ ] 5.17 Collect user feedback and iterate on UX
- [ ] 5.18 Deploy Phase 4 to production

## 6. Deployment and Maintenance

- [ ] 6.1 Create Dockerfile for dashboard container (Node.js + React build)
- [ ] 6.2 Create k3s manifests (Deployment, Service, Ingress) for dashboard
- [ ] 6.3 Configure Tailscale ingress for dashboard access
- [ ] 6.4 Set up ArgoCD API authentication (token in secret or env var)
- [ ] 6.5 Set up Glances API authentication if required
- [ ] 6.6 Create GitHub Actions CI/CD for building and deploying dashboard
- [ ] 6.7 Add monitoring/alerting if dashboard becomes unavailable
- [ ] 6.8 Document setup and configuration for future reference
- [ ] 6.9 Create runbook for troubleshooting common issues

## 7. Optional Stretch Goals

- [ ] 7.1 Add persistence of window state (minimize/maximize, scroll position)
- [ ] 7.2 Implement time-series metrics visualization (trends over hours/days)
- [ ] 7.3 Add resource allocation forecasting or trend analysis
- [ ] 7.4 Implement pod logs viewer (if user wants to access pod logs from dashboard)
- [ ] 7.5 Add service mesh observability if using Istio/Linkerd
- [ ] 7.6 Implement budget/quota tracking for resources
- [ ] 7.7 Add integration with Slack/Discord for critical alerts
- [ ] 7.8 Create dark mode toggle (optional; default is dark)
- [ ] 7.9 Add support for multiple ArgoCD clusters/projects
- [ ] 7.10 Implement YAML resource editor (edit and apply changes from dashboard)
