## Context

The v0 design system (Next.js 16 + Radix UI + TailwindCSS v4) exists independently from the current dashboard (Vite + React 19 + minimal styling). The v0 design includes:
- Comprehensive Radix-UI component primitives (dialog, select, accordion, etc.)
- Design tokens and theming infrastructure
- Command palette and modern interaction patterns
- Tailwind CSS v4 with PostCSS integration
- TypeScript-first component architecture

Current dashboard limitations:
- Minimal component library (only Panel, Card, Badge, Table, Button, Modal)
- No unified design tokens
- Vite-based (lightweight but requires consolidation with lib structure)
- No theme switching or dark mode support
- No Kubernetes deployment manifests

Goal: Unify into monorepo pattern where `apps/lib/*` contains shared, reusable components and design tokens that multiple apps can consume.

## Goals / Non-Goals

**Goals:**
- Migrate v0 component library into `apps/lib/ui-components` with proper exports
- Establish unified design tokens in `apps/lib/design-tokens` with Tailwind CSS v4 configuration
- Upgrade dashboard to consume from shared lib with enhanced components (command palette, charts, alerts)
- Create Kubernetes manifests for dashboard with service, ingress, and resource management
- Ensure TypeScript + Radix UI patterns are standardized across all UI development
- Support dark/light mode theming throughout the design system

**Non-Goals:**
- Migrate other apps (audiobookshelf, qbittorrent, etc.) to new component library (gradual opt-in)
- Build custom charting/visualization components (use recharts)
- Implement authentication/authorization in UI layer
- Create design system documentation site (focus on component code comments)

## Decisions

**Decision 1: Monorepo Structure for Shared Components**
- **Choice**: `apps/lib/ui-components` and `apps/lib/design-tokens` as local file dependencies in `package.json`
- **Rationale**: Matches current `@homelab/ui-components` and `@homelab/design-tokens` import pattern; enables atomic updates; avoids NPM publishing overhead for internal use
- **Alternative**: Central `components/` directory at repo root → harder to version independently
- **Alternative**: Separate NPM packages → adds publishing/versioning complexity for internal-only use

**Decision 2: Tailwind CSS v4 + PostCSS Pipeline**
- **Choice**: Use TailwindCSS v4 with PostCSS as single source of truth for styling
- **Rationale**: v0 design already uses v4; modern, smaller bundle; CSS-in-CSS approach reduces CSS-in-JS overhead
- **Alternative**: Keep CSS modules → fragmented styling across v0/dashboard patterns
- **Alternative**: Styled-components/Emotion → adds runtime JS overhead, harder to share tokens

**Decision 3: Component Library Export Strategy**
- **Choice**: Export individual components and compound patterns from `ui-components/src/index.ts`; design tokens as CSS variables and Tailwind config
- **Rationale**: Tree-shakeable imports; Radix UI patterns support this naturally
- **Alternative**: Re-export everything → larger bundles, less control over what's used

**Decision 4: Kubernetes Deployment Pattern**
- **Choice**: Create `manifests/apps/app-dashboard.yaml` with Service, Deployment, ConfigMap for theme/branding config
- **Rationale**: Matches existing manifest structure; enables easy service discovery and resource management; ConfigMap allows runtime configuration
- **Alternative**: Inline all config in Deployment → harder to manage secrets/config separately

**Decision 5: Vite + Next.js Component Compatibility**
- **Choice**: Build lib components as plain React/TypeScript (no framework-specific code); both Vite and Next.js can consume
- **Rationale**: Radix UI is framework-agnostic; Tailwind CSS works everywhere
- **Alternative**: Build separate Vite and Next.js versions → maintenance burden, redundancy

## Risks / Trade-offs

**Risk: TailwindCSS v4 vs v3 Mismatch**
- Dashboard currently uses v3, v0 design uses v4
- → Mitigation: Upgrade dashboard to v4 in same PR; test CSS output size; verify component compatibility

**Risk: Component API Surface Area**
- v0 has many Radix primitives; dashboard may only use subset
- → Mitigation: Tree-shake unused components; document which components are production-tested

**Risk: Kubernetes Resource Constraints**
- Dashboard resource needs unknown without load testing
- → Mitigation: Start with conservative requests (256Mi mem, 100m CPU); add HPA rules; monitor in cluster

**Risk: Design Token Consistency**
- Token values must remain synchronized between CSS and TypeScript
- → Mitigation: Single source of truth in Tailwind config; generate TS types if needed

**Risk: Breaking Changes to Existing Dashboard Styling**
- Current `.App.module.css` may conflict with new Tailwind approach
- → Mitigation: Parallel migration—new components use shared lib, old components work alongside; deprecate old styles gradually

## Migration Plan

1. **Phase 1: Copy and Consolidate Components** (1-2 hours)
   - Copy v0 `components/` → `apps/lib/ui-components/src/`
   - Copy v0 `styles/` + Tailwind config → `apps/lib/design-tokens/`
   - Update import paths; ensure TypeScript compilation succeeds

2. **Phase 2: Update Dashboard Dependencies** (30 min)
   - Upgrade `tailwindcss` to v4 in dashboard
   - Update `package.json` to import from `@homelab/ui-components` and `@homelab/design-tokens`
   - Verify no duplicate CSS or conflicts

3. **Phase 3: Integrate Enhanced Components** (1-2 hours)
   - Replace dashboard's custom Panel/Card with Radix-based versions
   - Add command palette component
   - Add recharts-based performance charts
   - Update theme provider

4. **Phase 4: Kubernetes Manifests** (30 min)
   - Create `manifests/apps/app-dashboard.yaml` with Service, Deployment, ConfigMap
   - Add resource requests/limits
   - Update `manifests/app-of-apps.yaml` to reference dashboard app

5. **Phase 5: Testing & Validation** (1 hour)
   - Unit tests for component exports
   - Build both dashboard and lib; verify no circular deps
   - Manual smoke tests in dev and local k8s cluster
   - Verify dark mode toggle works

6. **Rollback Strategy**
   - Git revert if issues; revert `package.json` changes to restore old component imports
   - Keep old `App.module.css` in git history for reference

## Open Questions

1. Should dashboard be a Next.js or Vite app? (Currently Vite—lock in decision or migrate?)
2. What Kubernetes namespace should dashboard deploy to?
3. Are there load/scale expectations for dashboard? (Affects resource requests)
4. Should design tokens be published to NPM for potential external use, or stay internal?
