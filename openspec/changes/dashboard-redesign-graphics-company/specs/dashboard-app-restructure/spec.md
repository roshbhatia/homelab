## ADDED Requirements

### Requirement: Dashboard is relocated to apps/dashboard
The dashboard application SHALL be moved from `dashboard/` at project root to `apps/dashboard/`. The old directory SHALL be removed after migration. The new location SHALL maintain the same Vite build configuration and entry point structure.

#### Scenario: Dashboard builds from new location
- **WHEN** `npm run build` is executed in `apps/dashboard`
- **THEN** it produces a dist/ folder with the compiled dashboard application

#### Scenario: Development server runs from new location
- **WHEN** `npm run dev` is executed in `apps/dashboard`
- **THEN** Vite serves the application on the configured port (e.g., localhost:5173)

### Requirement: Import paths are updated for new structure
All internal imports in dashboard SHALL be updated to reference the new location of `apps/lib/ui-components` and `apps/lib/design-tokens`. Vite path aliases (if used) SHALL be configured to resolve `@/lib/*` correctly from within `apps/dashboard`.

#### Scenario: Dashboard components import from lib
- **WHEN** a dashboard page imports Button from `@/lib/ui-components`
- **THEN** the import resolves correctly to the component in apps/lib/ui-components

#### Scenario: Design tokens are imported correctly
- **WHEN** dashboard imports `import { colors } from '@/lib/design-tokens'`
- **THEN** it resolves to the design-tokens package in apps/lib/design-tokens

### Requirement: Shared node_modules or workspace configuration is established
The project root package.json or workspace configuration (if using pnpm/npm workspaces) SHALL define relationships between apps/dashboard and apps/lib packages. Dependencies shared by both (React, Vite, TypeScript, Tailwind) MAY be deduplicated at workspace level.

#### Scenario: Workspace dependencies are resolved
- **WHEN** dependencies are installed at project root
- **THEN** both apps/dashboard and apps/lib have access to shared node_modules or are properly linked

### Requirement: Vite configuration supports local package imports
The Vite config in `apps/dashboard/vite.config.ts` SHALL include path alias configuration (e.g., `resolve.alias` or `viteResolve`) mapping `@/lib` to the correct location of apps/lib packages.

#### Scenario: Vite resolves path aliases
- **WHEN** a component imports from `@/lib/ui-components`
- **THEN** Vite correctly maps it to `../../lib/ui-components/index.ts` or similar

### Requirement: Dashboard package.json is independent but coordinated
The `apps/dashboard/package.json` SHALL list its own dependencies (React, Vite, Tailwind, etc.). It MAY reference `apps/lib` packages as local file dependencies (e.g., `"@dashboards/ui-components": "file:../lib/ui-components"`).

#### Scenario: Dashboard installs cleanly
- **WHEN** `npm install` is run in apps/dashboard
- **THEN** it installs dependencies and resolves local lib packages without errors

### Requirement: Build artifacts are independent
The dashboard build output (`apps/dashboard/dist`) SHALL be self-contained and deployable independently. It SHALL not require apps/lib to be built separately (though lib may be pre-built for performance).

#### Scenario: Dashboard builds without lib dependencies
- **WHEN** `npm run build` is executed in apps/dashboard
- **THEN** it completes successfully with lib components bundled into the output

### Requirement: Documentation is updated to reflect new structure
A `README.md` in `apps/dashboard` SHALL document:
1. New location and how to navigate to it
2. How to run dev/build/test commands
3. How to import from `apps/lib`
4. Any migration notes for developers

#### Scenario: Developer finds dashboard instructions
- **WHEN** a developer clones the repo and reads the dashboard README
- **THEN** they understand how to navigate to apps/dashboard and run it
