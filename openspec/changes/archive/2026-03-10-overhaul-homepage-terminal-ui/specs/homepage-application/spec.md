## ADDED Requirements

### Requirement: Service Connectivity Checking
The application SHALL periodically check the availability of registered services.

#### Scenario: Service is online
- **WHEN** the application boots or the refresh interval triggers
- **AND** a service URL is reachable via fetch
- **THEN** the service status is displayed as "ONLINE" with a white badge.

#### Scenario: Service is offline
- **WHEN** a service URL is unreachable
- **THEN** the service status is displayed as "OFFLINE" with a red badge.

### Requirement: Boot Sequence
The application SHALL display a terminal boot sequence upon initial load.

#### Scenario: Initial entry
- **WHEN** a user visits the homepage
- **THEN** the `TerminalBoot` component types out system initialization logs.
- **AND** the main dashboard reveals itself once the boot is complete.
