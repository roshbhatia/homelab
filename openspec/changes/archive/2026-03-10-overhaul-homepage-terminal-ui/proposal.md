## Why

The current homepage is a static HTML/CSS file that lacks the interactive capabilities and the sophisticated "Alien/MU-TH-UR 6000" visual language of our new design system. We are migrating it to a modern React application that utilizes `@homelab/ui-components` to provide a high-fidelity terminal interface, including animated boot sequences, CRT effects, and real-time telemetry.

## What Changes

- **NEW**: Created `apps/homepage` as a Vite + React + TypeScript application.
- **MIGRATION**: Moved the service directory logic and ASCII planet art from `manifests/homepage` to the new React app.
- **UPGRADE**: Implemented the "MU-TH-UR 6000" aesthetic using global CRT decorators and terminal-themed components.
- **ENHANCEMENT**: Added interactive elements like `TerminalBoot`, `Radar`, and `DataStream` to create an immersive "Weyland-Yutani" environment.
- **RESTRECTURE**: Prepared the application for modern deployment workflows within the `apps/` directory.

## Capabilities

### New Capabilities
- `homepage-application`: A proper React-based homepage replacing the static HTML file.
- `terminal-visualization`: High-fidelity visualization of the "__HOMELAB_SITE_SITE_HOST_2__" machine report using terminal-themed UI components.

## Impact

- **`apps/homepage`**: New application directory containing the source code.
- **`manifests/homepage`**: Will eventually need to be updated to deploy the new application instead of serving static files.
- **Design System**: Validates the end-to-end usability of `@homelab/ui-components` in a real application context.
