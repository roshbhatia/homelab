## ADDED Requirements

### Requirement: High-Density HUD
The top section of the application SHALL act as a Head-Up Display (HUD) for critical system data.

#### Scenario: Layout arrangement
- **WHEN** the dashboard is viewed
- **THEN** the `__HOMELAB_SITE_SITE_HOST_2__` title is prominently displayed on the left.
- **AND** the `Service Directory` list is positioned immediately below the title in a compact format.
- **AND** the `Orbital View` (Planet Art) is displayed in the top right at a reduced scale.

### Requirement: Main Terminal Body
The majority of the screen space SHALL be dedicated to the functional terminal.

#### Scenario: Screen hierarchy
- **WHEN** viewed on a desktop
- **THEN** the terminal occupies the entire width and the majority of the height below the HUD.
