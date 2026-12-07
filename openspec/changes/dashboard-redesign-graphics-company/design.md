## Context

The current dashboard uses react95 (Windows 95 UI components) with styled-components, creating a whimsical but inconsistent brand experience compared to rosslib and unchestrator. Both projects use Next.js/Tailwind for rosslib and would benefit from a unified design system. The dashboard serves as the primary UI for infrastructure monitoring and requires clear visual hierarchy, high contrast, and readable data presentation. We have established design references:
- **rosslib**: Component library patterns (Next.js, Tailwind, clean architecture)
- **Color scheme**: Black Metal palette (near-black backgrounds #000000-#333333, light text #c1c1c1, accent muted reds/grays)
- **Typography**: IoskeleyMono font (monospace, geometric, coding-appropriate)
- **Aesthetic**: Graphics company style (professional, grid-aligned, minimal ornamentation, high-contrast)

## Goals / Non-Goals

**Goals:**
- Establish unified design system usable across apps/ applications
- Create `apps/lib/ui-components` as reusable, published component library
- Implement high-contrast, readable monitoring dashboard using black-metal palette
- Match rosslib's technical patterns (TypeScript, component composition, build configuration)
- Support typography consistency using IoskeleyMono across all text
- Make font distribution mechanism clear (embedded, npm, or CDN)

**Non-Goals:**
- Change dashboard's functional requirements (it monitors the same systems)
- Create comprehensive design token system (focus on color, typography; spacing uses tailwind defaults)
- Migrate rosslib or unchestrator to this system (each can adopt incrementally)
- Replace Vite build system (keep existing build tooling)
- Support light mode (dark-only aesthetic)

## Decisions

### 1. **Directory Structure: `apps/` Folder Pattern**
**Decision**: Move dashboard to `apps/dashboard/`, create `apps/lib/ui-components/` for shared components, separate `apps/lib/design-tokens/` for CSS variables and constants.

**Rationale**: Scales for future applications (analytics app, settings UI, etc.). Monorepo-style structure matches modern practices. Separates concerns: app code, shared UI, design system.

**Alternatives Considered**:
- Keep dashboard at project root with symlink to lib → Less discoverable, harder to manage as apps grow
- Single monolithic component directory → Couples dashboard to component decisions, makes reuse harder

### 2. **Component Library Framework: CSS Modules + Tailwind**
**Decision**: Build components using CSS Modules for scoped styles + Tailwind for utility-based layout/spacing. Match rosslib's approach exactly.

**Rationale**: rosslib uses Tailwind + Next.js successfully. Consistent patterns reduce cognitive load. Tailwind provides excellent defaults for accessibility and responsive design. CSS Modules prevent class conflicts.

**Alternatives Considered**:
- Keep styled-components → Inconsistent with rosslib, harder to share tokens across projects
- Tailwind-only (no CSS Modules) → Less control over complex component styling, harder to enforce color semantics

### 3. **Color Implementation: CSS Variables + TypeScript Constants**
**Decision**: Export black-metal palette as:
- CSS custom properties (`--color-bg-primary: #000000`, etc.) for use in Tailwind/CSS modules
- TypeScript object (`colors: { bgPrimary: '#000000', ... }`) for programmatic access in components

**Rationale**: CSS variables work with Tailwind config. TypeScript constants enable IDE autocompletion and type safety. Two parallel systems ensure flexibility.

**Alternatives Considered**:
- CSS-only variables → No type safety or IDE help in TS components
- Just TypeScript constants → Can't be overridden in CSS, harder for static styling

### 4. **Typography: Font Delivery via npm Package + CSS Imports**
**Decision**: Host IoskeleyMono font files in `apps/lib/fonts/` (or separate npm package), import via `@font-face` in base CSS, reference with `font-family: "IoskeleyMono"`.

**Rationale**: Keeps fonts versioned with codebase. Self-hosted avoids CDN latency and third-party dependencies. Clear npm package structure for future distribution.

**Alternatives Considered**:
- CDN (Google Fonts, Bunny) → Less control, adds external dependency, potential privacy/latency issues
- Bundled inline → Increases bundle size, harder to update

### 5. **Component Library Scope: Minimal, Focused Set**
**Decision**: Start with essential monitoring components: Button, Card, Badge (status), Table, Modal, Panel. Defer advanced components (Tooltip, Dropdown, etc.) until needed.

**Rationale**: Prevents over-engineering. Monitoring UI is relatively simple. Can extend based on actual usage. Matches graphics company aesthetic (less is more).

**Alternatives Considered**:
- Full design system (50+ component types) → Over-scope, slow to deliver, maintenance burden
- No components, just tokens → Duplicates code across dashboard

### 6. **Styling Approach: Design Tokens Exported from Lib**
**Decision**: `apps/lib/ui-components` exports:
- Component React modules (Button.tsx, Card.tsx, etc.)
- CSS variable definitions (base.css with --color-, --font-, --spacing-)
- TypeScript design token object (for programmatic access)
Dashboard imports components + injects CSS variables in root layout.

**Rationale**: Clean dependency graph. Components are self-contained but use shared tokens. Dashboard can override tokens if needed. Clear what's custom vs. system.

**Alternatives Considered**:
- Components include hardcoded colors → Inflexible, can't customize across apps
- Only export tokens, no components → Forces duplicate component code in each app

### 7. **Data Visualization Approach: Minimal Charts, Focus on Clarity**
**Decision**: Use simple, high-contrast components for data: metric cards (value + label + trend), status indicators (color + text), progress bars. Avoid complex charts initially.

**Rationale**: Infrastructure monitoring prioritizes clarity over beauty. Black-metal palette (high contrast) works well for simple indicators. Can add charting libraries (recharts, visx) if needed later.

**Alternatives Considered**:
- Rich charting (Chart.js, Recharts, D3) → Adds complexity, may fight black-metal aesthetic
- Text-only display → Loses visual scanning benefit

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| Font licensing/distribution unclear | Research IoskeleyMono license (SIL OFL 1.1 should be permissive); document font redistribution policy early |
| Tailwind bloat if not configured correctly | Explicitly configure `content` paths to include all apps; use PurgeCSS to strip unused utilities |
| Black-metal palette hard to read on some monitors | Test contrast ratios (WCAG AA: 4.5:1 for text); adjust if needed (e.g., brighten secondary text to #d0d0d0) |
| Components feel generic/boring without refinement | Graphics company aesthetic values function over decoration—iterate on polish based on real usage |
| apps/ structure splits code across directories | Clear documentation and consistent import patterns needed; consider monorepo tooling (pnpm workspaces) if it grows |
| Vite build doesn't support workspace dependencies well | May need manual `npm link` or npm workspaces config; monitor Vite support for package exports |

## Migration Plan

1. **Phase 1**: Create folder structure (`apps/dashboard/`, `apps/lib/ui-components/`, `apps/lib/design-tokens/`)
2. **Phase 2**: Set up design token system (colors, fonts, spacing as CSS + TS exports)
3. **Phase 3**: Build core component library (Button, Card, Badge, Table, Panel) using new tokens
4. **Phase 4**: Migrate dashboard page-by-page, replacing react95 components with new lib components
5. **Phase 5**: Remove react95 dependency, clean up styled-components, finalize Tailwind config
6. **Rollback**: Keep git history; revert to `main` and restore `dashboard/` folder if major issues arise

## Open Questions

1. Should IoskeleyMono be a separate npm package or bundled in apps/lib? (Affects distribution/versioning)
2. Do we need dashboard dark mode toggle or is dark-only sufficient? (Currently assuming dark-only)
3. Should `apps/lib/ui-components` be published to npm registry or used as local workspace? (Affects external consumption)
4. Are there existing dashboards/monitoring patterns we should reference for consistency? (Query rosslib UX team if exists)
