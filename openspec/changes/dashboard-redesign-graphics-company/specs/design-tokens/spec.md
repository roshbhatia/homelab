## ADDED Requirements

### Requirement: Color palette implements black-metal scheme
The design token system SHALL define a color palette based on the black-metal scheme:
- **Background**: #000000 (base), #121212, #222222, #333333 (increasingly lighter backgrounds)
- **Text**: #c1c1c1 (primary), #999999 (secondary), #888888 (tertiary)
- **Status colors**: healthy (#5f8787), warning (#a06666), critical (#dd9999), unknown (#808080)
- **Accents**: muted grays and reds, avoiding brightness

Colors SHALL be exported as CSS custom properties and TypeScript constants.

#### Scenario: CSS variables define color palette
- **WHEN** a CSS file uses `var(--color-bg-primary)`
- **THEN** it resolves to `#000000`

#### Scenario: TypeScript module exports color constants
- **WHEN** importing `colors` from design-tokens
- **THEN** `colors.bgPrimary` equals `"#000000"` and IDE provides autocomplete

#### Scenario: Status colors are available
- **WHEN** a status badge needs to display "warning" state
- **THEN** `colors.statusWarning` or `var(--color-status-warning)` returns `#a06666`

### Requirement: Typography tokens define IoskeleyMono font system
The system SHALL define typography tokens with:
- **Font family**: IoskeleyMono (monospace) for all text
- **Font sizes**: base (14px), small (12px), large (16px), heading (18px, 20px, 24px)
- **Font weights**: regular (400), medium (500), bold (700)
- **Line heights**: tight (1.2), normal (1.5), relaxed (1.75)
- **Letter spacing**: normal, increased for headings

Tokens SHALL be available as CSS custom properties and TypeScript object.

#### Scenario: Font family CSS variable is available
- **WHEN** a component uses `font-family: var(--font-family-mono)`
- **THEN** it renders in IoskeleyMono

#### Scenario: TypeScript provides font size tokens
- **WHEN** importing `typography` from design-tokens
- **THEN** `typography.fontSize.base` equals `"14px"` and `typography.fontFamily.mono` equals `"IoskeleyMono"`

#### Scenario: Heading font sizes are defined
- **WHEN** an H1 or title component needs styling
- **THEN** `typography.fontSize.heading1` and appropriate font weight are available

### Requirement: Spacing tokens provide consistent rhythm
The system SHALL define spacing tokens (8px base unit):
- **Spacing scale**: 4px (0.5x), 8px (1x), 12px (1.5x), 16px (2x), 24px (3x), 32px (4x), 48px (6x), 64px (8x)
- Exported as CSS custom properties: `--spacing-1`, `--spacing-2`, etc.
- Exported as TypeScript constants: `spacing.xs`, `spacing.sm`, `spacing.md`, `spacing.lg`, etc.

#### Scenario: Spacing CSS variables are available
- **WHEN** a component uses `padding: var(--spacing-2)`
- **THEN** it resolves to `16px`

#### Scenario: TypeScript spacing constants are available
- **WHEN** importing `spacing` from design-tokens
- **THEN** `spacing.md` equals `"16px"` and all scales are typed

### Requirement: Design tokens are exported from apps/lib/design-tokens package
The package located at `apps/lib/design-tokens` SHALL have:
- **package.json** with `main`, `types`, and `exports` fields pointing to compiled/source files
- **colors.ts** exporting `colors` object with typed keys
- **typography.ts** exporting `typography` object with nested structure (fontFamily, fontSize, fontWeight, lineHeight, letterSpacing)
- **spacing.ts** exporting `spacing` object mapping scale names to pixel values
- **index.ts** re-exporting all objects
- **base.css** with `@font-face` rules for IoskeleyMono and all CSS custom property definitions
- **index.css** importing and re-exporting base.css

#### Scenario: All exports are importable
- **WHEN** importing from `@/lib/design-tokens`
- **THEN** both `import { colors, typography, spacing }` and `import '@/lib/design-tokens/index.css'` work

### Requirement: Tailwind configuration uses design tokens
The Tailwind config at project root and `apps/dashboard` SHALL reference design tokens for colors, fonts, and spacing. Custom Tailwind theme SHALL extend with design token values.

#### Scenario: Tailwind color classes use palette
- **WHEN** using Tailwind class `bg-black-metal-bg-primary`
- **THEN** it applies the correct black-metal background color from tokens

### Requirement: Documentation specifies token usage patterns
A `README.md` in `apps/lib/design-tokens` SHALL document:
1. How to import CSS vs. TypeScript tokens
2. When to use each (CSS for styling, TypeScript for dynamic values)
3. Examples of applying tokens in components
4. How to extend tokens if needed by specific apps
5. Token versioning strategy

#### Scenario: Developer can follow documented patterns
- **WHEN** a developer reads design-tokens README
- **THEN** they understand how to use colors in CSS Modules, apply spacing with Tailwind, and import font-face
