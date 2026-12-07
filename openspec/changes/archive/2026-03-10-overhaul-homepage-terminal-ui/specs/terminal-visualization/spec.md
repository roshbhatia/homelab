## ADDED Requirements

### Requirement: CRT Visual Effects
The application SHALL apply global CRT simulation effects to the entire interface.

#### Scenario: Visual rendering
- **WHEN** the main dashboard is visible
- **THEN** scanlines, phosphor flicker, and a bloom glow are applied via the `crt-screen` CSS classes.

### Requirement: Planetary Visualization
The application SHALL render the "__HOMELAB_SITE_SITE_HOST_2__" ASCII planet art.

#### Scenario: Displaying planet
- **WHEN** the dashboard is rendered
- **THEN** the ASCII art from `planet.txt` is displayed within a terminal-themed Card.
