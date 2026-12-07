## 1. Project Setup

- [x] 1.1 Add `@ladle/react`, `vite`, and `@tailwindcss/vite` as devDependencies in `apps/lib/ui-components/package.json`
- [x] 1.2 Add `dev:ladle` (`ladle serve`) and `build:ladle` (`ladle build`) scripts to `apps/lib/ui-components/package.json`
- [x] 1.3 Create `apps/lib/ui-components/vite.config.ts` with `@tailwindcss/vite` plugin

## 2. Ladle Global Provider

- [x] 2.1 Create `apps/lib/ui-components/.ladle/components.tsx` that imports `globals.css` from `@homelab/design-tokens` and wraps stories with `ThemeProvider`

## 3. Foundation Stories

- [x] 3.1 Create `apps/lib/ui-components/src/stories/foundations.stories.tsx` with color token swatches showing all CSS variables (background, foreground, primary, secondary, muted, accent, destructive, border, input, ring, chart-1 through chart-5)
- [x] 3.2 Add typography samples to foundations stories showing Geist and Geist Mono at various sizes
- [x] 3.3 Add spacing and radius token visualization to foundations stories showing sm, md, lg, xl radii

## 4. Component Stories

- [x] 4.1 Create `apps/lib/ui-components/src/components/ui/button.stories.tsx` with stories for default, secondary, destructive, outline, ghost, and link variants
- [x] 4.2 Create `apps/lib/ui-components/src/components/ui/card.stories.tsx` with stories showing Card composition (Header, Title, Description, Content, Footer)
- [x] 4.3 Create `apps/lib/ui-components/src/components/ui/badge.stories.tsx` with stories for default, secondary, destructive, and outline variants
- [x] 4.4 Create `apps/lib/ui-components/src/components/ui/input.stories.tsx` with stories for default, placeholder, disabled, and with-label states
- [x] 4.5 Create `apps/lib/ui-components/src/components/ui/dialog.stories.tsx` with a story showing trigger → open dialog with header, description, and footer
- [x] 4.6 Create `apps/lib/ui-components/src/components/ui/table.stories.tsx` with a story showing headers, rows, and cells with sample data
- [x] 4.7 Create `apps/lib/ui-components/src/components/ui/tabs.stories.tsx` with a story showing TabsList, TabsTrigger, and TabsContent with multiple panels

## 5. Verification

- [x] 5.1 Run `npm run dev:ladle` and verify the server starts, all stories render, and Tailwind classes resolve correctly
