## Why

Current dashboard uses a retro Windows 95 aesthetic with react95 component library, which creates a visual disconnect from the graphics company brand identity we've established in rosslib and unchestrator. The existing design is playful but lacks the professionalism and clarity needed for operational monitoring. By adopting a unified design system aligned with our other products, we establish visual consistency across the entire ecosystem while maintaining simplicity and readability appropriate for infrastructure dashboards.

## What Changes

- **Restructure**: Move dashboard from `dashboard/` to `apps/dashboard/` to align with multi-application structure; create `apps/lib/ui-components/` shared component library
- **Design Language**: Replace react95 component library with custom components using black-metal color scheme (#000000, #121212, #222222, #333333, #c1c1c1, accent grays/reds)
- **Typography**: Adopt IoskeleyMono font for entire interface (monospace, clean geometric style, strong coding aesthetic)
- **Architecture**: Implement component system modeled after rosslib's approach: clear separation of presentational/container components, type-safe props, minimal abstraction
- **Styling**: Migrate from styled-components to CSS modules + tailwind (matching rosslib's stack) for consistency and maintainability
- **Visual Hierarchy**: Implement graphics-company aesthetic: grid-based layout, high contrast, generous whitespace, clear data presentation (no skeuomorphism, no chrome)
- **Removed**: react95 component library, react95-specific styling and theme patterns, styled-components dependency

## Capabilities

### New Capabilities
- `ui-component-library`: Reusable component library (Button, Card, Table, Status Badge, Modal, Panel) using black-metal colors and IoskeleyMono font, exported from `apps/lib/ui-components`
- `dashboard-app-restructure`: Dashboard application relocated to `apps/dashboard/` with updated import paths and build configuration
- `design-tokens`: Color palette, typography scales, and spacing system exported as CSS variables and TypeScript constants for use across apps
- `data-visualization`: Minimal, high-contrast data display components (status indicators, metric cards, system health displays) appropriate for infrastructure monitoring
- `graphics-company-branding`: Visual identity applying clean industrial aesthetic: grid alignment, high contrast, monospace typography, minimal ornamentation

### Modified Capabilities
- (None - this is a greenfield redesign of the dashboard)

## Impact

- **Code Location**: Dashboard moves from project root to `apps/dashboard/`, requiring updated import paths and documentation
- **Dependencies**: Remove `react95` and `styled-components`, standardize on `tailwindcss` (already in rosslib)
- **Build System**: Vite configuration remains; `apps/lib/ui-components` becomes buildable/publishable package
- **Styling**: All components re-implemented with CSS Modules + Tailwind for consistency with rosslib
- **Font Requirements**: IoskeleyMono font files must be distributed (either via npm package or embedded in `apps/lib`)
- **Design Consistency**: Components and patterns must match rosslib's standards (TypeScript, component composition, naming)
