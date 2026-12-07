## ADDED Requirements

### Requirement: Terminal Aesthetic Overrides
All components SHALL utilize the terminal visual aesthetic by default, removing modern web styling paradigms.

#### Scenario: Rendering a Card component
- **WHEN** a Card component is rendered
- **THEN** it must have `rounded-none` corners, a pure black (`#000000`) background, and a thick solid border.

#### Scenario: Rendering text elements
- **WHEN** typographic elements (headers, labels, buttons) are rendered
- **THEN** they must utilize the `IoskeleyMono` font, be uppercase, and use the defined Amber (`#FFB000`) or Green (`#4AF626`) high-contrast text color tokens.

### Requirement: Component Terminal Variants
Core interactive elements SHALL support a explicit `terminal` variant.

#### Scenario: Button terminal variant
- **WHEN** a Button is rendered with `variant="terminal"`
- **THEN** it displays with a transparent background, a solid amber border, amber text, and applies an inverted hover state.
