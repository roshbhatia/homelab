## ADDED Requirements

### Requirement: React95-themed UI Foundation
The homepage SHALL be built using the React95 component library, styled with a dark theme that preserves the original ASCII art aesthetic and dark color palette of the current homepage.

#### Scenario: Dashboard loads with React95 styling
- **WHEN** user navigates to the homepage
- **THEN** the interface displays using React95 components (windows, buttons, panels, taskbar) with a dark color scheme consistent with the original design

#### Scenario: ASCII art is integrated into layout
- **WHEN** the dashboard is displayed
- **THEN** the original ASCII art is visible as a background element or decorative component, maintaining visual continuity with the previous design

#### Scenario: Dark theme applies to all elements
- **WHEN** the application renders
- **THEN** all React95 components use dark background and light text, with sufficient contrast for readability (WCAG AA minimum)

### Requirement: Taskbar and Application Launcher
The dashboard SHALL display a taskbar (bottom of screen) showing global status and providing quick access to major features (ArgoCD, Metrics, Processes).

#### Scenario: Taskbar displays always
- **WHEN** the dashboard is open
- **THEN** the taskbar is visible at the bottom with minimized application buttons and status indicators

#### Scenario: User opens application from taskbar
- **WHEN** user clicks a taskbar button (e.g., "ArgoCD", "Metrics")
- **THEN** the corresponding window appears/focuses on screen

#### Scenario: Taskbar shows online/offline status
- **WHEN** the dashboard starts or API connectivity changes
- **THEN** the taskbar displays an icon indicating connection status to ArgoCD and Glances APIs

### Requirement: Window Management
The dashboard SHALL support opening, minimizing, maximizing, and closing windows. Users can arrange multiple windows simultaneously.

#### Scenario: User opens multiple windows
- **WHEN** user launches separate dashboard features
- **THEN** each feature appears in a resizable, draggable window; multiple windows can be visible at once

#### Scenario: User minimizes a window
- **WHEN** user clicks the minimize button on a window
- **THEN** the window closes and adds a button to the taskbar; clicking the taskbar button restores the window

#### Scenario: User closes a window
- **WHEN** user clicks the close button on a window
- **THEN** the window disappears and no longer appears on taskbar until relaunched
