## ADDED Requirements

### Requirement: Component Library Exports
The system SHALL export a set of React components from `@homelab/ui-components` that are built on Radix-UI primitives and styled with TailwindCSS.

#### Scenario: UI component import
- **WHEN** a developer imports `{ Button, Card, Dialog }` from `@homelab/ui-components`
- **THEN** the imports resolve without errors and components render with default styling

#### Scenario: Component tree-shaking
- **WHEN** an application bundles components from `@homelab/ui-components`
- **THEN** unused components are tree-shaken from the final bundle (no dead code)

### Requirement: Radix-UI Primitives Integration
The system SHALL provide access to Radix-UI components (Dialog, Select, Accordion, Tooltip, etc.) with consistent TailwindCSS styling.

#### Scenario: Radix component usage
- **WHEN** a developer uses `<Dialog>` from the library
- **THEN** the component includes all Radix-UI accessibility features (ARIA attributes, keyboard navigation)

#### Scenario: Component composition
- **WHEN** composing components (e.g., `<Card><Button>Click</Button></Card>`)
- **THEN** components layer correctly without CSS conflicts

### Requirement: TypeScript Type Definitions
The system SHALL provide complete TypeScript type definitions for all exported components.

#### Scenario: Type checking
- **WHEN** a developer writes component code with TypeScript strict mode enabled
- **THEN** type errors are caught at compile time, not runtime

#### Scenario: PropTypes inference
- **WHEN** hovering over a component in an IDE
- **THEN** JSDoc or TypeScript definitions show prop types and descriptions

### Requirement: Component Variants and States
The system SHALL support variants (e.g., size, color, intent) using class-variance-authority (CVA) patterns.

#### Scenario: Button with variants
- **WHEN** using `<Button variant="destructive" size="lg">`
- **THEN** the button renders with correct styling for those variant combinations

#### Scenario: Visual consistency
- **WHEN** using multiple component variants across an application
- **THEN** all variants use design tokens from the unified design system

### Requirement: Local File Dependency Resolution
The system SHALL resolve component library from local `../lib/ui-components` path via `package.json` file dependencies.

#### Scenario: NPM local dependency
- **WHEN** running `npm install` in a consuming application
- **THEN** dependencies resolve from the local file path, not NPM registry

#### Scenario: Development changes propagate
- **WHEN** a developer modifies a component in `apps/lib/ui-components/src`
- **THEN** consuming applications see the changes without rebuilding the library

### Requirement: Component Documentation Comments
The system SHALL include JSDoc comments for all public components describing purpose, props, and usage.

#### Scenario: Auto-documentation
- **WHEN** a developer hovers over a component in their IDE
- **THEN** they see description, parameter types, and example usage

#### Scenario: Storybook compatibility
- **WHEN** components are documented with JSDoc/TypeScript
- **THEN** tools can generate component catalogs and documentation sites
