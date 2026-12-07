## Context

The current `apps/lib/ui-components` package uses Ladle. While fast, Ladle lacks the robust ecosystem required to build a deeply customized, immersive "design system" environment that mimics a hardware terminal (specifically, the MU-TH-UR 6000 interface from the Alien franchise). We need global CSS injection for CRT effects, rich MDX documentation for corporate-style manuals, and robust thematic control.

## Goals / Non-Goals

**Goals:**
- Fully migrate from Ladle to Storybook (React/Vite).
- Implement a global Storybook decorator that applies a "CRT Monitor" visual wrapper (scanlines, vignette, phosphor glow) to all stories.
- Override existing shadcn components via Tailwind theme to achieve a "brutalist terminal" aesthetic (pure black backgrounds, sharp corners, amber/green high-contrast text).
- Automatically or systematically generate `.stories.tsx` for the ~60 existing components currently hidden in the `/ui` folder.

**Non-Goals:**
- We are NOT rewriting the underlying Radix primitives or the functional logic of the shadcn components. We are strictly re-skinning them.
- We are NOT building new components from scratch, only styling existing ones and building stories.

## Decisions

1. **Storybook over Ladle**: Storybook supports complex global decorators, MDX documentation, and advanced addons. We need this heavy-lifting to simulate the "Weyland-Yutani OS" environment.
2. **Global CRT Decorator**: Instead of styling each component to look like a screen, components will be styled flat (but brutalist) and the Storybook preview wrapper will apply the screen-level CSS (scanlines, blur, vignette). This ensures components are usable in the real app (which will provide its own screen wrapper) while looking perfect in the docs.
3. **Typography & Grid**: We will strictly enforce `IoskeleyMono` across the entire component library. `rounded-none` will be applied globally to eliminate all soft corners.

## Risks / Trade-offs

- **Risk: CSS Bleed**: The global CRT decorator in Storybook might affect Storybook's own UI.
  - **Mitigation**: Ensure the decorator is strictly scoped to the `iframe` preview canvas.
- **Risk: Component Bloat**: Manually writing 60+ story files is tedious.
  - **Mitigation**: We will utilize an automated script or methodical approach to scaffold basic `[Component].stories.tsx` files.
