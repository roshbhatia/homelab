## Why

The `@homelab/ui-components` library has 60+ Radix/shadcn components and a full design token system (`@homelab/design-tokens`), but no way to browse, preview, or iterate on them visually. Adding Ladle provides a zero-config, Vite-native local dev server for vibe-coding components with AI and previewing the entire design system in one place.

## What Changes

- Add `@ladle/react` as a dev dependency to `apps/lib/ui-components`
- Add Ladle config (`.ladle/` directory) with global CSS/theme provider wiring
- Add `dev:ladle` and `build:ladle` scripts to `apps/lib/ui-components/package.json`
- Create a "Foundations" story showcasing design tokens (colors, typography, spacing, radii)
- Create stories for a representative set of core components (Button, Card, Badge, Input, Dialog, Table, Tabs)
- Add a Vite config for Ladle that resolves Tailwind CSS and monorepo paths

## Capabilities

### New Capabilities
- `ladle-integration`: Ladle dev server setup, global provider wiring, Vite config, and npm scripts
- `component-stories`: Co-located `.stories.tsx` files for core UI components
- `design-token-stories`: Foundations/token visualization stories for colors, typography, spacing

### Modified Capabilities

## Impact

- `apps/lib/ui-components/package.json`: new devDependencies and scripts
- `apps/lib/ui-components/.ladle/`: new config directory with global provider
- `apps/lib/ui-components/src/`: new `*.stories.tsx` files co-located with components
- `apps/lib/design-tokens/src/globals.css`: consumed (read-only) by Ladle's global provider
- No changes to the build output or existing component code
