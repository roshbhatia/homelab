## Why

The current dashboard uses a minimal Vite + React setup, while a production-ready v0 design exists with modern UI components, Radix-UI primitives, and comprehensive design patterns. Consolidating these into a unified component library enables consistent UI patterns across all homelab applications, reduces duplication, and provides a foundation for scalable web interface development. This merge also ensures all web services can share design tokens and component implementations for synergistic UX across the platform.

## What Changes

- Migrate v0 design's component library (Radix-UI based) into `apps/lib/ui-components`
- Consolidate design tokens and styling system from v0 into `apps/lib/design-tokens`
- Upgrade dashboard to use unified component library and design system
- Create a reusable, monorepo-friendly apps/ui structure for shared React components
- Ensure all components are properly typed with TypeScript
- Add Kubernetes manifests for dashboard deployment with proper service definitions and resource constraints
- Implement command palette, theming, and modern component patterns from v0 in dashboard

## Capabilities

### New Capabilities
- `unified-ui-library`: Consolidated Radix-UI component library with Tailwind CSS integration, shared across all applications
- `design-system`: Centralized design tokens (colors, spacing, typography, shadows) and theming infrastructure with dark/light mode support
- `dashboard-components`: Dashboard-specific components (metrics cards, alert panels, service status displays, performance charts)
- `command-palette`: Global keyboard-driven command palette with fuzzy search for navigation and actions
- `kubernetes-deployment`: Kubernetes manifests for dashboard with proper service, ingress, resource limits, and ConfigMap support for configuration

### Modified Capabilities
<!-- Existing capabilities whose REQUIREMENTS are changing -->

## Impact

- **Code**: `apps/lib/ui-components`, `apps/lib/design-tokens`, `apps/dashboard/src`
- **Dependencies**: Adds Radix UI, class-variance-authority, cmdk, recharts, tailwind-merge, sonner (toast notifications)
- **Build System**: Consolidates Next.js component patterns into Vite-based dashboard and shared library exports
- **Kubernetes**: Introduces dashboard deployment manifest for cluster integration
- **Breaking Changes**: Existing dashboard styling may need updates to match unified design system
