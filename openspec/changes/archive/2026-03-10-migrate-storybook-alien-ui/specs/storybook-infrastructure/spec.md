## ADDED Requirements

### Requirement: Storybook Environment
The design system SHALL be served via Storybook using Vite and React, completely replacing Ladle.

#### Scenario: Running the dev server
- **WHEN** a developer executes `npm run dev:storybook`
- **THEN** Storybook launches and serves the component library on a local port.

### Requirement: CRT Terminal Decorator
The Storybook preview environment SHALL wrap all component stories in a visual container simulating a CRT terminal.

#### Scenario: Viewing a component
- **WHEN** a user views any component in the Storybook canvas
- **THEN** the component is rendered against a pure black background with global CSS scanlines and a subtle phosphor glow effect applied.

### Requirement: Story Generation
Every component exported by the `ui-components` package SHALL have an accompanying `.stories.tsx` file.

#### Scenario: Component documentation completeness
- **WHEN** the Storybook sidebar is inspected
- **THEN** all ~60 underlying components (Buttons, Cards, Modals, etc.) are visible and categorized under "Hardware", "Terminals", or "Ship Systems".
