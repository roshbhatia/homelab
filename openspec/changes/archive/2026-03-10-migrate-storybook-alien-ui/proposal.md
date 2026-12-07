## Why

The current Ladle-based component documentation is functionally bare and visually generic. We are upgrading the entire UI aesthetic of the dashboard/homelab applications to a "Weyland-Yutani Corp / MU-TH-UR 6000" theme (industrial brutalism, CRT phosphor terminals, high contrast). Storybook provides a richer environment for this, allowing us to build a global CRT screen decorator, use themes, write extensive MDX documentation (corporate spec manuals), and fully catalog the ~60 existing components that are currently hidden.

## What Changes

- **BREAKING**: Replace Ladle with Storybook and Vite integrations (`@storybook/react-vite`, etc.).
- Build a global Storybook decorator that wraps all components in a "CRT Terminal" environment (scanlines, phosphor glow, amber/green coloring).
- Reskin all existing shadcn/Radix components in `apps/lib/ui-components/src/components/ui/` with brutalist, high-contrast, terminal-style design tokens (true black backgrounds, 2px solid borders, sharp corners).
- Add terminal-specific variants (e.g., `variant="terminal"`) to core atomic components like `Button`, `Card`, `Badge`.
- Restructure the Storybook directory layout into "Ship Systems" (Archives, Hardware, Terminals, Ship Systems) for thematic consistency.
- Automatically generate standard Storybook stories (`*.stories.tsx`) for the entire existing component library.

## Capabilities

### New Capabilities
- `storybook-infrastructure`: The overarching capability for rendering the component library via Storybook, including custom MDX docs and global decorators.
- `terminal-design-system`: The visual design capability defining the strict "Weyland-Yutani" CSS, Tailwind theme overrides, CRT text effects, and strict terminal grid layouts.

### Modified Capabilities
- (No existing capabilities to modify, as the core Ladle implementation was never formally spec'd or utilized.)

## Impact

- **`apps/lib/ui-components/`**: Entirely overhauled to support Storybook stories and terminal-style variants.
- **`apps/lib/design-tokens/`**: Updates to color palettes, spacing, and typography to rigidly support the MU-TH-UR 6000 aesthetic.
- **Developer Workflow**: `npm run dev:ladle` and `build:ladle` replaced with standard Storybook commands.
