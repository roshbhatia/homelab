## 1. Consolidate Component Library

- [ ] 1.1 Copy v0 `components/` directory to `apps/lib/ui-components/src/components/`
- [ ] 1.2 Copy v0 `hooks/` directory to `apps/lib/ui-components/src/hooks/`
- [ ] 1.3 Copy v0 `lib/` utilities to `apps/lib/ui-components/src/lib/`
- [ ] 1.4 Create `apps/lib/ui-components/src/index.ts` with barrel exports for all components
- [ ] 1.5 Update import paths in copied files to use relative imports (remove v0-specific paths)
- [ ] 1.6 Verify TypeScript compilation succeeds in ui-components library

## 2. Consolidate Design Tokens

- [ ] 2.1 Copy v0 `styles/globals.css` to `apps/lib/design-tokens/src/globals.css`
- [ ] 2.2 Copy v0 `tailwind.config.mjs` to `apps/lib/design-tokens/tailwind.config.ts`
- [ ] 2.3 Copy v0 `postcss.config.mjs` to `apps/lib/design-tokens/postcss.config.js`
- [ ] 2.4 Copy v0 `components.json` (shadcn/ui config) to `apps/lib/design-tokens/` if applicable
- [ ] 2.5 Create `apps/lib/design-tokens/src/tokens.json` with design token definitions (colors, spacing, etc.)
- [ ] 2.6 Create `apps/lib/design-tokens/src/index.ts` to export tokens as TypeScript constants
- [ ] 2.7 Update package.json in design-tokens to export tailwind config properly

## 3. Update Dashboard Dependencies and Build Config

- [ ] 3.1 Upgrade tailwindcss in dashboard from v3 to v4 in package.json
- [ ] 3.2 Update dashboard postcss.config.js to v4 syntax
- [ ] 3.3 Add `@homelab/ui-components` as file dependency in dashboard package.json
- [ ] 3.4 Add `@homelab/design-tokens` as file dependency in dashboard package.json
- [ ] 3.5 Update dashboard tailwind.config.js to import config from `@homelab/design-tokens`
- [ ] 3.6 Update dashboard index.css to import globals from design-tokens
- [ ] 3.7 Run `npm install` in dashboard directory and verify no conflicts
- [ ] 3.8 Verify dashboard builds successfully with `npm run build`

## 4. Migrate Dashboard Components

- [ ] 4.1 Update dashboard App.tsx to import components from `@homelab/ui-components`
- [ ] 4.2 Replace custom Panel component usage with Radix-based Panel from shared library
- [ ] 4.3 Replace custom Card component usage with Radix-based Card from shared library
- [ ] 4.4 Replace custom Badge component usage with library version
- [ ] 4.5 Replace custom Table component usage with library version
- [ ] 4.6 Replace custom Modal component usage with Radix Dialog
- [ ] 4.7 Delete local App.module.css and use Tailwind + component classes instead
- [ ] 4.8 Verify all components render correctly in dev mode

## 5. Add Command Palette to Dashboard

- [ ] 5.1 Import cmdk library (or Radix Command) from v0 design
- [ ] 5.2 Create CommandPalette.tsx component in dashboard or lib
- [ ] 5.3 Integrate command palette keyboard shortcut (Cmd+K) into App.tsx
- [ ] 5.4 Define available commands (Refresh, Alerts, Export, Settings)
- [ ] 5.5 Implement command execution handlers
- [ ] 5.6 Test keyboard navigation and filtering in command palette

## 6. Add Performance Charts to Dashboard

- [ ] 6.1 Install recharts dependency in dashboard if not present
- [ ] 6.2 Create LineChart component for historical metrics display
- [ ] 6.3 Create BarChart component for service comparison
- [ ] 6.4 Update dashboard App.tsx to render charts with mock data
- [ ] 6.5 Test responsive behavior of charts on different screen sizes
- [ ] 6.6 Verify chart interactions (hover, tooltip) work correctly

## 7. Implement Theme Provider

- [ ] 7.1 Copy theme-provider.tsx from v0 to apps/lib/ui-components/src/
- [ ] 7.2 Update dashboard to wrap App with ThemeProvider
- [ ] 7.3 Implement theme toggle button in dashboard header
- [ ] 7.4 Test dark mode activation and CSS variable substitution
- [ ] 7.5 Verify theme preference persists in localStorage
- [ ] 7.6 Test system preference detection on first load

## 8. Create Kubernetes Manifests

- [ ] 8.1 Create manifests/apps/app-dashboard.yaml with Deployment spec
- [ ] 8.2 Add Service definition in dashboard manifest
- [ ] 8.3 Add ConfigMap for dashboard environment variables (API_BASE_URL, THEME, etc.)
- [ ] 8.4 Configure resource requests (cpu: 100m, memory: 256Mi)
- [ ] 8.5 Configure resource limits (cpu: 500m, memory: 512Mi)
- [ ] 8.6 Add liveness probe (HTTP GET to /health or root path)
- [ ] 8.7 Add readiness probe (HTTP GET to /health or root path)
- [ ] 8.8 Add labels for app=dashboard, version tracking
- [ ] 8.9 Update manifests/app-of-apps.yaml to reference dashboard app

## 9. Test and Validation

- [ ] 9.1 Build ui-components library successfully
- [ ] 9.2 Build design-tokens library successfully
- [ ] 9.3 Build dashboard with both libraries imported
- [ ] 9.4 Verify no circular dependency warnings during build
- [ ] 9.5 Test dashboard in dev mode with hot reload
- [ ] 9.6 Test dashboard production build with `npm run build`
- [ ] 9.7 Verify CSS output size (no significant increase)
- [ ] 9.8 Smoke test all components render without errors
- [ ] 9.9 Test dark mode toggle functionality
- [ ] 9.10 Test command palette (Cmd+K, search, execution)

## 10. Kubernetes Integration Testing

- [ ] 10.1 Apply dashboard manifest to local Kubernetes cluster
- [ ] 10.2 Verify dashboard Deployment creates pods successfully
- [ ] 10.3 Verify dashboard Service is accessible via DNS
- [ ] 10.4 Check liveness and readiness probe status
- [ ] 10.5 Port-forward to dashboard and verify UI loads
- [ ] 10.6 Test ConfigMap configuration injection
- [ ] 10.7 Verify dashboard pod can resolve internal service names (if needed)
- [ ] 10.8 Check resource usage matches allocated requests

## 11. Documentation and Cleanup

- [ ] 11.1 Update apps/lib/ui-components/README.md with component list and usage examples
- [ ] 11.2 Update apps/lib/design-tokens/README.md with token documentation
- [ ] 11.3 Update apps/dashboard/README.md with build and deployment instructions
- [ ] 11.4 Add CONTRIBUTING.md guidelines for adding new components
- [ ] 11.5 Remove unused old component files from dashboard
- [ ] 11.6 Update main README.md with UI architecture overview
- [ ] 11.7 Create architecture diagram in docs/ showing component relationships
- [ ] 11.8 Add example .env.example for dashboard configuration

## 12. Final Integration and Merge

- [ ] 12.1 Create feature branch for all changes
- [ ] 12.2 Commit component library consolidation
- [ ] 12.3 Commit design token consolidation
- [ ] 12.4 Commit dashboard migration to new components
- [ ] 12.5 Commit Kubernetes manifests
- [ ] 12.6 Commit documentation updates
- [ ] 12.7 Run full test suite (if available)
- [ ] 12.8 Create pull request with comprehensive description
- [ ] 12.9 Request code review from team
- [ ] 12.10 Merge to main branch after approval
