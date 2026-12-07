## Context

Your homelab currently serves applications via Tailscale with ArgoCD managing deployments and Glances monitoring system health. The homepage is a static landing page. You want to evolve it into an interactive cluster operations dashboard using React95—a retro UI toolkit that aligns with your aesthetic while providing modern interactivity. This requires integrating two REST APIs (ArgoCD and Glances) and designing a layout that surfaces the most critical cluster information with thoughtful UX.

The dashboard must work within your existing infrastructure: it will be served as a static/SSG site or React app alongside other services, and will make cross-origin API calls to ArgoCD and Glances (requiring CORS or proxy configuration).

## Goals / Non-Goals

**Goals:**
- Create a React95-themed homepage that honors your original ASCII art and dark aesthetic
- Integrate ArgoCD API to display app sync status, health, and enable key operations (sync, force sync, refresh, resource-level management)
- Integrate Glances API to surface cluster metrics and process monitoring
- Design a cohesive dashboard layout using component gallery patterns (taskbar, windows, panels, status indicators) to create a native application feel
- Delight users with thoughtful interactions: smooth state transitions, clear visual feedback, responsive error handling
- Maintain performance: efficient API polling, optimized component rendering, graceful degradation if APIs are unavailable

**Non-Goals:**
- Building a full cluster management UI (e.g., no YAML editing, pod terminal access, namespace creation)
- Custom visualization library development (use existing charting libraries if needed)
- Replacing ArgoCD or Glances UIs entirely—this is a curated summary and control interface
- Supporting mobile/responsive design (target desktop/Tailscale client experience)

## Decisions

### 1. Architecture: Client-Side SPA with API Proxy Layer
**Decision**: Build as a React Single Page Application that makes direct calls to ArgoCD and Glances APIs, with an optional HTTP proxy middleware to handle CORS and authentication.

**Rationale**: 
- Direct API calls simplify deployment (no backend required) and keep data fresh with client-side polling
- Proxy layer decouples authentication/CORS complexity from the UI
- Allows serving as static files or alongside k3s services

**Alternatives Considered**:
- Backend aggregation service: More complex, adds deployment overhead, but would centralize auth and caching. Rejected for MVP simplicity.
- GraphQL layer: Overkill for current scope; REST APIs sufficient.

### 2. State Management: React Context + Hooks
**Decision**: Use React Context API with custom hooks for ArgoCD and Glances state, avoiding heavyweight Redux for this use case.

**Rationale**: 
- Sufficient for UI state and API data management at this scope
- Simpler mental model than Redux, faster to implement
- Can refactor to Redux if complexity grows

**Alternatives Considered**:
- Redux: Premature optimization; adds boilerplate
- Zustand: Lighter than Redux but unnecessary for current state complexity

### 3. UI Component Library: React95
**Decision**: Use react95 library as the primary component system, with custom dark-themed variants.

**Rationale**: 
- Directly addresses aesthetic requirement (retro, ASCII-friendly)
- Provides accessible, established components (windows, buttons, panels, taskbar)
- Active community and component gallery for design reference

**Alternatives Considered**:
- Custom CSS-in-JS: More work, less cohesive theming
- Modern UI kit (Material-UI, Chakra): Conflicts with retro aesthetic

### 4. Layout Pattern: Multi-Window Taskbar Interface
**Decision**: Structure dashboard as a "desktop" with resizable/minimizable windows for each major feature area (ArgoCD Apps, Cluster Metrics, Processes) and a taskbar for navigation and status.

**Rationale**: 
- Aligns with React95 paradigm and user familiarity with retro OS
- Allows focusing on one operational area while keeping others accessible
- Natural place for global status indicators (online/offline, API health)
- Delightful—feels like a purposeful application, not a web dashboard

**Alternatives Considered**:
- Single-page scrolling dashboard: Less immersive, harder to focus on task
- Tabbed interface: Fewer visual affordances, less fun

### 5. ArgoCD Integration Scope
**Decision**: Prioritize applications list → sync operations → resource tree → logs → diffs, in that order of initial implementation.

**Rationale**: 
- Applications list with status is the primary entry point; gives immediate cluster health
- Sync operations (manual, force, refresh) are the most common manual interactions
- Resource tree provides helpful context for troubleshooting
- Logs and diffs support advanced debugging workflows

**Alternatives Considered**:
- Resource-first navigation: Less intuitive for ops workflows
- Hiding advanced features: Users expect them

### 6. Glances Integration Approach
**Decision**: Poll Glances API for core metrics (CPU, memory, disk, network) and process list; update every 5 seconds with UI debouncing.

**Rationale**: 
- 5s interval balances real-time visibility with API load
- Process list directly supports the "delight user" goal (understand what's running)
- Glances already has REST API; no need to invoke binary directly

**Alternatives Considered**:
- Real-time WebSocket: Glances doesn't expose this; polling sufficient
- Agent on host: Over-engineered for read-only metrics

### 7. Data Fetching & Caching
**Decision**: Use axios with a custom request interceptor for retry logic and error handling; implement basic in-memory caching with TTL (e.g., app list cached 30s, metrics cached 5s).

**Rationale**: 
- Axios handles retries, timeouts, and error formatting elegantly
- Simple TTL cache prevents API hammering while keeping data reasonably fresh
- Fallback to stale data if API unavailable improves resilience

**Alternatives Considered**:
- SWR or React Query: Useful but adds dependency; custom solution sufficient for MVP
- No caching: Excessive API calls under normal load

### 8. Component Gallery Reference
**Decision**: Use component gallery patterns (https://component.gallery/design-systems/) as layout vocabulary: primary app window, secondary panels, status indicators, command buttons, context menus.

**Rationale**: 
- Ensures cohesive, recognizable design language
- Guides placement of UI elements (e.g., detailed view in main window, quick actions in taskbar)
- Improves discoverability of features

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| **CORS Issues with ArgoCD/Glances** | Implement HTTP proxy middleware (simple Node.js or use k3s ingress with rewrite rules). Test early in Phase 2. |
| **API Authentication** | ArgoCD requires token; store in localStorage and refresh on 401. Glances typically no auth; configure if needed. Document setup. |
| **Stale Data / Sync Conflicts** | Poll aggressively for changes (5s metrics, 10s app status). Show last-update timestamp. Warn if manual op conflicts with auto-sync. |
| **Performance: Too Many Open Windows** | Limit to 3-4 windows open simultaneously. Hide/minimize others. Could add window manager helpers (cascade, tile). |
| **Glances Process List Noise** | Add filtering/search by name. Start with top processes by CPU/memory, allow expanding full list. |
| **Missing Features (Resource Editing, Pod Logs)** | Scope explicitly to Phase 4 stretch goals. MVP focuses on read + sync ops only. Communicates to users what's available. |

## Migration Plan

**Phase 1 (Homepage Refresh)**:
1. Create React project structure with React95 theming
2. Preserve ASCII art as background or decorative element
3. Deploy as static site or within existing k3s setup
4. No API integration yet; static layout only

**Phase 2 (ArgoCD Integration)**:
1. Set up proxy middleware or ingress rules for CORS
2. Implement ArgoCD API client with auth (token in localStorage)
3. Build app list window with status display
4. Implement sync / force-sync operations
5. Test against your actual ArgoCD instance

**Phase 3 (Glances Integration)**:
1. Validate Glances REST API availability in your cluster
2. Implement metrics API client
3. Build metrics window and process monitor
4. Configure polling interval and cache TTL

**Phase 4 (UX Polish & Layout)**:
1. Design multi-window layout with taskbar
2. Implement window manager (minimize, resize, focus)
3. Add visual feedback for operations (loading states, success toasts, error modals)
4. Implement keyboard shortcuts for power users
5. Gather feedback and iterate

**Rollback**: Keep original homepage in version control; if React95 build fails, serve static fallback.

## Open Questions

1. **Glances API Access**: Is Glances exposed via your k3s cluster or only locally? Does it require authentication?
2. **ArgoCD Token Management**: Where should the ArgoCD API token be stored? Hardcoded for your personal use, or should it support multiple users?
3. **CORS Strategy**: Will you use an ingress proxy, a simple Node.js middleware, or configure CORS headers on the services themselves?
4. **Window Persistence**: Should the dashboard remember open windows and their positions between refreshes?
5. **Dark Theme Customization**: React95 has limited dark theme support; should we customize CSS variables, or accept the available presets?
6. **Polling Strategy**: Should polling be adaptive (faster when dashboard is focused, slower in background tabs)?
