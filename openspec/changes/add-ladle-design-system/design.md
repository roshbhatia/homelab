## Context

`@homelab/ui-components` is a shadcn/Radix-based React component library with 60+ components, using Tailwind CSS v4 with oklch design tokens defined in `@homelab/design-tokens`. The library builds with `tsc` and a custom `build.js` to `dist/`. There is currently no visual preview or documentation server — components are only visible when consumed by apps like the dashboard.

## Goals / Non-Goals

**Goals:**
- Add a local Ladle dev server to `apps/lib/ui-components` for browsing components and design tokens
- Wire Tailwind CSS + design tokens so stories render identically to production apps
- Create foundational stories (tokens, colors, typography) and stories for core components
- Keep story format simple and AI-friendly for future vibe-coding

**Non-Goals:**
- Full Storybook migration or addon ecosystem
- Visual regression testing or CI integration for stories
- Modifying any existing component code or build output
- Creating stories for every single component (start with representative set)

## Decisions

### Ladle over Storybook
Ladle is Vite-native, zero-config, and uses CSF-compatible story format. Stories are plain TSX exports — the simplest format for AI to generate. If we outgrow it, stories migrate 1:1 to Storybook with no changes.

### Co-located stories
Stories live next to their components as `*.stories.tsx` files in `src/components/ui/`. This keeps related code together and makes it obvious which components have stories.

### Global provider via `.ladle/components.tsx`
Ladle's global provider mechanism wraps all stories with the ThemeProvider and imports `globals.css`. This ensures stories render with the same tokens and theme switching as production apps.

### Tailwind CSS 4 + Vite config
A `vite.config.ts` at the ui-components root configures `@tailwindcss/vite` so Ladle processes Tailwind utility classes. This matches how the dashboard app already handles Tailwind.

### Foundation stories as regular stories
Design token visualization (colors, typography, spacing, radii) is implemented as regular Ladle stories rather than MDX docs pages. This keeps everything in the same simple TSX format.

## Risks / Trade-offs

- [Tailwind v4 + Ladle compatibility] → Mitigated by using `@tailwindcss/vite` plugin, same approach as the dashboard app
- [Story maintenance burden] → Mitigated by starting with only ~7 core components; stories are simple enough to regenerate with AI
- [Monorepo path resolution] → Mitigated by using relative imports within the library; Vite resolves `@homelab/design-tokens` via workspace
