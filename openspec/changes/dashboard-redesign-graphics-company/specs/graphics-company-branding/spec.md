## ADDED Requirements

### Requirement: Visual aesthetic follows graphics company principles
The dashboard interface SHALL adhere to a professional graphics company design aesthetic:
- **Grid-aligned layout**: all elements snap to an 8px or 16px grid; layouts use CSS Grid or Flexbox with consistent spacing
- **High contrast**: black-metal color palette with strong text/background separation; WCAG AA contrast ratios (4.5:1) minimum for all text
- **Monospace typography**: IoskeleyMono font exclusively for all UI text (no serif or variable-width fonts)
- **Minimal ornamentation**: no rounded corners (except small focus outlines), no drop shadows, no gradients, no skeuomorphism
- **Generous whitespace**: padding and margins consistent with spacing scale; no cramped layouts
- **Clear hierarchy**: use font size, weight, color, and position to distinguish primary, secondary, and tertiary information

#### Scenario: Layout respects grid alignment
- **WHEN** a card, button, or input is placed on the page
- **THEN** its position and size align to an 8px grid (verifiable by inspecting computed styles)

#### Scenario: Typography is consistently monospace
- **WHEN** any text is rendered in the dashboard
- **THEN** `font-family` resolves to IoskeleyMono (verified in DevTools)

#### Scenario: Color contrast is accessible
- **WHEN** analyzing any text element with DevTools or accessibility checker
- **THEN** foreground/background color contrast ratio is >= 4.5:1 (WCAG AA)

#### Scenario: Interface lacks skeuomorphic styling
- **WHEN** inspecting CSS for any element
- **THEN** no `box-shadow`, `border-radius`, `gradient`, or similar decorative effects appear (except intentional focus states or dividers)

### Requirement: Button and interactive element styling is minimal
Buttons, links, and interactive elements SHALL:
- Use flat, solid colors from the black-metal palette (no gradients, no shadows)
- Show clear **hover state** (e.g., slight background color change, inversion, or subtle border highlight)
- Show clear **active/pressed state** (background change indicating click feedback)
- Show clear **focus state** (visible outline for keyboard navigation, e.g., 2px border in accent color)
- Use **disabled state** with reduced opacity (#808080 text) to indicate non-actionable buttons

#### Scenario: Button hover state is visible
- **WHEN** mouse hovers over a button
- **THEN** the background or text color changes slightly (e.g., #222222 background becomes #333333), clearly indicating interactivity

#### Scenario: Button focus state is keyboard-accessible
- **WHEN** a button is focused via Tab key
- **THEN** a visible outline or border appears (at least 2px) in a contrasting color from the black-metal palette

#### Scenario: Disabled button is clearly non-interactive
- **WHEN** a button is disabled
- **THEN** its text color is #808080 (gray) and cursor is `not-allowed`

### Requirement: Card and panel containers use consistent structure
Containers (cards, panels, modals) SHALL:
- Have a subtle **border** or **background separation** from the main background (e.g., #121212 on #000000, or a 1px border in #222222)
- Include **padding** using design token spacing (typically 16px or 24px)
- Use **consistent corners**: square corners (no `border-radius`) for geometric consistency
- Show **clear hierarchy**: title/header visually distinct from content via font size, weight, or separator line

#### Scenario: Card is visually distinct from background
- **WHEN** a card is rendered on the dashboard
- **THEN** it is clearly separated from the #000000 background (e.g., #121212 background or #222222 border)

#### Scenario: Card header is hierarchically clear
- **WHEN** a card with a title is rendered
- **THEN** the title uses a larger font size or bold weight than body text, and is separated from content (e.g., by a 1px #222222 divider line)

### Requirement: Icons (if used) are minimal and clear
If icons are used in the dashboard, they SHALL:
- Be **monochrome** (matching text colors from black-metal palette, typically #c1c1c1)
- Use **simple geometric shapes** (no complex illustrations, no gradients)
- Scale to **clear sizes** (at least 16x16px for UI controls)
- Include **accessible alt-text** or aria-labels for screen readers

#### Scenario: Status icon is monochrome and clear
- **WHEN** a status indicator icon is displayed (e.g., checkmark, warning triangle, X)
- **THEN** it is a simple shape in a single color from the palette (#5f8787, #a06666, or #dd9999) and scales to at least 16x16px

### Requirement: Focus and keyboard navigation are visible
The dashboard SHALL support keyboard navigation with clearly visible focus indicators:
- **Tab key**: cycles through interactive elements
- **Focus outline**: visible 2-3px border or outline in an accent color (e.g., muted red or gray border)
- **Logical order**: tab order matches visual reading order (left-to-right, top-to-bottom)
- **Skip links**: optional skip-to-content link for accessibility

#### Scenario: Tab key navigates through buttons and inputs
- **WHEN** pressing Tab repeatedly
- **THEN** focus cycles through buttons, inputs, and links in logical order (verified by visible outline or border)

#### Scenario: Focus outline is always visible
- **WHEN** any interactive element receives focus (via Tab or click)
- **THEN** a visible outline/border appears (not `outline: none`)

### Requirement: Spacing and alignment are consistent
All layouts SHALL use the established spacing scale (4px, 8px, 12px, 16px, 24px, 32px, 48px, 64px):
- **Padding**: inside containers, use multiples of 8px (16px or 24px typical)
- **Margin**: between components, use multiples of 8px
- **Gap**: in flex/grid layouts, use multiples of 8px
- **Alignment**: elements align to vertical and horizontal grid lines

#### Scenario: Card padding is consistent
- **WHEN** inspecting a card's padding in DevTools
- **THEN** it is exactly 16px or 24px (a multiple of 8px), matching the spacing scale

#### Scenario: Component gaps are uniform
- **WHEN** multiple buttons or cards are rendered in a row
- **THEN** the gap between them is consistent (e.g., 16px) across all instances

### Requirement: Dark mode is the only visual theme
The dashboard interface SHALL support only dark mode (black-metal aesthetic). No light mode toggle or light theme assets SHALL be present.

#### Scenario: Dark mode is applied automatically
- **WHEN** dashboard loads
- **THEN** black-metal color palette is applied by default, no theme selector is visible

### Requirement: Text is readable and sized appropriately
All text in the dashboard SHALL:
- Use **minimum 12px font size** (smaller text is only for non-critical details)
- Use **line-height of at least 1.5** for body text (readability)
- Use **appropriate font weights**: regular (400) for body, medium/bold (500+) for headers and emphasis
- Avoid **all-caps** text except for very short labels or symbols

#### Scenario: Body text is readable
- **WHEN** reading dashboard content
- **THEN** body text is at least 14px and has line-height >= 1.5 (verified in DevTools)

#### Scenario: Headers use emphasis appropriately
- **WHEN** a section title or card header is displayed
- **THEN** it uses bold weight (600+) or larger size (18px+) than body text
