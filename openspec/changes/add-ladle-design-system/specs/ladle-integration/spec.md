## ADDED Requirements

### Requirement: Ladle dev server runs from ui-components package
The `apps/lib/ui-components` package SHALL have a `dev:ladle` script that starts a local Ladle dev server, and a `build:ladle` script that produces a static build of the story browser.

#### Scenario: Start dev server
- **WHEN** user runs `npm run dev:ladle` in `apps/lib/ui-components`
- **THEN** Ladle starts a local dev server with HMR serving all discovered `*.stories.tsx` files

#### Scenario: Build static site
- **WHEN** user runs `npm run build:ladle` in `apps/lib/ui-components`
- **THEN** Ladle produces a static build in the default output directory

### Requirement: Global provider wraps all stories
A `.ladle/components.tsx` file SHALL exist that imports `globals.css` from `@homelab/design-tokens` and wraps all stories with the `ThemeProvider` component.

#### Scenario: Stories render with design tokens
- **WHEN** any story is rendered in the Ladle dev server
- **THEN** the story has access to all CSS custom properties defined in `globals.css` (e.g., `--background`, `--primary`, `--foreground`)

#### Scenario: Theme switching works
- **WHEN** user toggles between light and dark themes in Ladle
- **THEN** the stories re-render with the corresponding token values from `:root` or `.dark`

### Requirement: Vite config handles Tailwind CSS
A `vite.config.ts` SHALL exist at the `apps/lib/ui-components` root that configures `@tailwindcss/vite` so Tailwind utility classes resolve correctly in stories.

#### Scenario: Tailwind classes render in stories
- **WHEN** a story uses a component with Tailwind utility classes (e.g., `bg-primary`, `text-foreground`)
- **THEN** the classes resolve to correct CSS values based on the design tokens

### Requirement: Required dev dependencies
The package SHALL add `@ladle/react`, `vite`, and `@tailwindcss/vite` as devDependencies.

#### Scenario: Dependencies installed
- **WHEN** user runs `npm install` in the workspace
- **THEN** `@ladle/react`, `vite`, and `@tailwindcss/vite` are available in `apps/lib/ui-components/node_modules`
