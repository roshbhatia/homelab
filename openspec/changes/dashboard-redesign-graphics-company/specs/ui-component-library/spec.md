## ADDED Requirements

### Requirement: Core components exported from apps/lib/ui-components
The system SHALL provide a reusable component library at `apps/lib/ui-components` exporting Button, Card, Badge, Table, Panel, and Modal components. Each component SHALL accept TypeScript props with strict typing. Components SHALL use CSS Modules for scoped styling and apply design tokens from the shared design system.

#### Scenario: Button component accepts standard props
- **WHEN** a Button component is imported and used with `label`, `onClick`, `disabled`, `variant` props
- **THEN** it renders with correct styling, responds to click events, and respects disabled state

#### Scenario: Card component provides layout container
- **WHEN** a Card is rendered with children and optional `title` and `accent` props
- **THEN** it displays as a black-metal styled container with proper spacing, title if provided, and accent color if specified

#### Scenario: Badge displays status indicators
- **WHEN** a Badge is rendered with `status` prop (e.g., "healthy", "warning", "critical") and optional `label`
- **THEN** it displays with the correct color from the status color palette and readable text

#### Scenario: Table component displays structured data
- **WHEN** a Table is rendered with `columns` (array of header objects) and `rows` (array of data objects)
- **THEN** it renders headers, displays all rows with data aligned to columns, and applies alternating row backgrounds for readability

#### Scenario: Panel component provides flexible container
- **WHEN** a Panel is rendered with `title`, optional `actions` (button array), and children
- **THEN** it displays with header containing title and action buttons, separated content area, and consistent padding using design tokens

#### Scenario: Modal component handles overlays
- **WHEN** Modal is rendered with `isOpen`, `title`, `onClose` props, and children
- **THEN** it displays centered overlay with backdrop, title, close button, and content area

### Requirement: Components use design tokens from apps/lib/design-tokens
All components in the library SHALL import and apply color, typography, and spacing tokens from `apps/lib/design-tokens`. No hardcoded colors, font sizes, or spacing values SHALL appear in component CSS.

#### Scenario: Component applies color token correctly
- **WHEN** a Button component renders
- **THEN** it uses `var(--color-button-bg)` and `var(--color-text-primary)` from CSS variables, not hardcoded values

#### Scenario: Component respects typography token
- **WHEN** a Card component renders text
- **THEN** it uses `font-family: var(--font-family-mono)` and font size tokens from the design system

### Requirement: Components support responsive behavior
Components SHALL work correctly on small (mobile) and large (desktop) screens. Table, Panel, and Card components SHALL stack or adjust layout on small screens.

#### Scenario: Table responds to small screen
- **WHEN** Table is rendered on a screen smaller than 768px
- **THEN** it switches to a card-based or single-column layout rather than horizontal scroll

#### Scenario: Button group maintains alignment
- **WHEN** multiple Button components are rendered in a container on any screen size
- **THEN** they maintain proper spacing and alignment (flex layout)

### Requirement: Components export TypeScript types
The library package.json SHALL export a `types` field pointing to generated TypeScript definitions. All component props interfaces SHALL be exported from an `index.d.ts` file.

#### Scenario: Component types are available
- **WHEN** a developer imports a component in TypeScript
- **THEN** IDE shows autocomplete for props, type checking enforces required/optional props

### Requirement: Design token library exports as CSS and TypeScript
The `apps/lib/design-tokens` package SHALL export:
1. CSS file with `--color-*`, `--font-*`, `--spacing-*` custom properties
2. TypeScript module exporting `colors`, `typography`, `spacing` objects with the same values

#### Scenario: CSS variables are available
- **WHEN** a page imports design-tokens CSS
- **THEN** all `var(--color-bg-primary)` and similar references resolve to correct values

#### Scenario: TypeScript constants are available
- **WHEN** a developer imports `from '@/lib/design-tokens'` in TypeScript
- **THEN** `colors.bgPrimary` is available with type checking and IDE autocomplete

### Requirement: Font files are bundled and referenced
The `apps/lib` SHALL include IoskeleyMono font files (TTF/WOFF2). A base CSS file SHALL define `@font-face` rules for all font weights. Documentation SHALL specify how to import this CSS in consuming applications.

#### Scenario: Font loads in application
- **WHEN** an app imports design-tokens CSS or includes base.css
- **THEN** IoskeleyMono is registered and available via `font-family: "IoskeleyMono"`

### Requirement: Component library is buildable and publishable
The `apps/lib/ui-components` folder SHALL include a build configuration (package.json with build script, tsconfig.json) allowing it to be built as a standalone npm package or used as local workspace dependency.

#### Scenario: Library builds to distribution files
- **WHEN** `npm run build` is executed in apps/lib/ui-components
- **THEN** it generates `dist/` folder with ES modules, CommonJS, and TypeScript definitions

#### Scenario: Dashboard imports from library
- **WHEN** dashboard imports Button from `@/lib/ui-components`
- **THEN** the component resolves correctly (via package.json exports or TypeScript path alias)
