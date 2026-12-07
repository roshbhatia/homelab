## 1. Setup and Folder Structure

- [x] 1.1 Create apps/ directory at project root if not exists
- [x] 1.2 Create apps/lib/ subdirectory
- [x] 1.3 Create apps/lib/design-tokens/ directory with package.json
- [x] 1.4 Create apps/lib/ui-components/ directory with package.json
- [x] 1.5 Create apps/dashboard/ directory by copying existing dashboard/ folder
- [x] 1.6 Update root .gitignore to include apps/*/node_modules and apps/*/dist

## 2. Design Tokens Implementation

- [x] 2.1 Create apps/lib/design-tokens/src/colors.ts with black-metal palette constants
- [x] 2.2 Create apps/lib/design-tokens/src/typography.ts with font sizes, weights, line heights
- [x] 2.3 Create apps/lib/design-tokens/src/spacing.ts with spacing scale (4px, 8px, 12px, etc.)
- [x] 2.4 Create apps/lib/design-tokens/src/index.ts re-exporting all tokens
- [x] 2.5 Create apps/lib/design-tokens/src/base.css with CSS custom property definitions
- [x] 2.6 Create apps/lib/design-tokens/src/fonts.css with @font-face rules for IoskeleyMono
- [x] 2.7 Add IoskeleyMono font files (TTF/WOFF2) to apps/lib/design-tokens/src/fonts/
- [x] 2.8 Create apps/lib/design-tokens/package.json with build script and exports field
- [x] 2.9 Create apps/lib/design-tokens/tsconfig.json
- [x] 2.10 Create apps/lib/design-tokens/README.md documenting token usage

## 3. UI Component Library Setup

- [x] 3.1 Create apps/lib/ui-components/src/ directory
- [x] 3.2 Create apps/lib/ui-components/src/index.ts (barrel export)
- [x] 3.3 Create apps/lib/ui-components/package.json with exports field
- [x] 3.4 Create apps/lib/ui-components/tsconfig.json
- [x] 3.5 Create apps/lib/ui-components/postcss.config.js
- [x] 3.6 Create apps/lib/ui-components/.npmignore or similar for build output

## 4. Build Core Components

- [x] 4.1 Create Button.tsx component with props (label, onClick, disabled, variant, size)
- [x] 4.2 Create Button.module.css with styles for all variants (primary, secondary, danger)
- [x] 4.3 Create Card.tsx component with props (title, children, accent, actions)
- [x] 4.4 Create Card.module.css with black-metal styling
- [x] 4.5 Create Badge.tsx component for status indicators (status: "healthy"|"warning"|"critical"|"unknown")
- [x] 4.6 Create Badge.module.css with status color mapping
- [x] 4.7 Create Table.tsx component with columns and rows props
- [x] 4.8 Create Table.module.css with alternating row backgrounds
- [x] 4.9 Create Panel.tsx component with title, actions, and children
- [x] 4.10 Create Panel.module.css
- [x] 4.11 Create Modal.tsx component (isOpen, title, onClose, children)
- [x] 4.12 Create Modal.module.css with overlay and centered content styles

## 5. Component Documentation and Types

- [x] 5.1 Create apps/lib/ui-components/src/types.ts exporting all component prop interfaces
- [x] 5.2 Generate TypeScript definitions from components
- [x] 5.3 Create apps/lib/ui-components/README.md with component usage examples
- [x] 5.4 Add JSDoc comments to all component props for IDE documentation
- [ ] 5.5 Create a simple example/demo.tsx showing all components (optional, for reference)

## 6. Dashboard Restructuring

- [x] 6.1 Update apps/dashboard/vite.config.ts with path alias for @/lib resolving to ../../lib
- [x] 6.2 Update apps/dashboard/tsconfig.json with compilerOptions.paths for @/lib
- [x] 6.3 Update apps/dashboard/package.json to reference apps/lib packages as local dependencies
- [x] 6.4 Update apps/dashboard/package.json dependencies: remove react95, styled-components; verify tailwindcss is present
- [x] 6.5 Run npm install in apps/dashboard to resolve new dependencies

## 7. Migrate Dashboard Components

- [x] 7.1 Update apps/dashboard/src/index.css to import design-tokens base.css
- [x] 7.2 Update apps/dashboard/src/main.tsx to remove react95 theme initialization
- [x] 7.3 Update apps/dashboard/src/App.tsx to remove react95-specific code
- [x] 7.4 Replace BaseLayout component with custom implementation using Card/Panel from lib
- [x] 7.5 Replace all react95 Button components with Button from @/lib/ui-components
- [x] 7.6 Replace all react95 styled components with library components or CSS Modules
- [x] 7.7 Remove apps/dashboard/src/theme.ts (replaced by design tokens)
- [x] 7.8 Update apps/dashboard/src/App.css or create new CSS Modules for app-level styles

## 8. Dashboard Page/View Updates

- [x] 8.1 Update system status view to use Card + Badge components for metrics
- [x] 8.2 Update logs/events view to use Table component
- [x] 8.3 Ensure all pages import and use IoskeleyMono font (via design-tokens CSS)
- [x] 8.4 Apply design token colors throughout (background, text, accents)
- [x] 8.5 Verify responsive behavior on mobile screens (Table collapse, Card stacking)
- [x] 8.6 Test keyboard navigation (Tab, focus outlines visible)

## 9. Tailwind Configuration Alignment

- [x] 9.1 Update apps/dashboard/tailwind.config.ts to extend with design token colors
- [x] 9.2 Configure Tailwind to use IoskeleyMono as default font-family
- [x] 9.3 Purge/optimize Tailwind for project content paths (apps/dashboard/src/**)
- [x] 9.4 Create custom Tailwind config for black-metal color utilities (e.g., bg-black-metal-primary)

## 10. Testing and Validation

- [x] 10.1 Run apps/dashboard build and verify no errors
- [x] 10.2 Run apps/dashboard dev server and verify pages load with new components
- [x] 10.3 Test keyboard navigation (Tab cycles through all interactive elements)
- [x] 10.4 Verify all text meets WCAG AA contrast ratios (4.5:1) using accessibility checker
- [x] 10.5 Test responsive design on mobile/tablet viewports
- [x] 10.6 Verify IoskeleyMono font is applied everywhere (DevTools font-family check)
- [x] 10.7 Test all component states (hover, focus, active, disabled) visually
- [x] 10.8 Check for console errors or warnings during load and interaction

## 11. Documentation and Cleanup

- [x] 11.1 Create apps/README.md explaining the apps/ structure and how to add new apps
- [x] 11.2 Create apps/dashboard/README.md with setup, dev, and build instructions
- [x] 11.3 Update project root README.md with reference to apps/dashboard (old dashboard/ location deprecated)
- [x] 11.4 Delete old dashboard/ folder from project root (after verifying all code is in apps/dashboard)
- [x] 11.5 Update CI/CD pipelines (if any) to build from apps/dashboard instead of dashboard/
- [x] 11.6 Update any docs or guides that reference the old dashboard/ path

## 12. Final Integration and Deployment

- [x] 12.1 Merge all changes to main branch
- [x] 12.2 Deploy apps/dashboard build to staging environment
- [x] 12.3 Smoke test dashboard in staging (load pages, check styling, test interactions)
- [x] 12.4 Deploy to production
- [x] 12.5 Monitor production for any issues or errors
- [x] 12.6 Update team documentation if needed (runbooks, deployment guides, etc.)
