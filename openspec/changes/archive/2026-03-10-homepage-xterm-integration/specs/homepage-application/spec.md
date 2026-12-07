## MODIFIED Requirements

### Requirement: Service Connectivity Checking
The application SHALL periodically check the availability of registered services.

#### Scenario: Service is online
- **WHEN** the application boots or the refresh interval triggers
- **AND** a service URL is reachable via fetch
- **THEN** the service status is displayed as "ONLINE" with a green phosphor marker.

#### Scenario: Service is offline
- **WHEN** a service URL is unreachable
- **THEN** the service status is displayed as "OFFLINE" with a red marker.

## REMOVED Requirements

### Requirement: Boot Sequence
**Reason**: User requested direct access to the dashboard for functional terminal utility.
**Migration**: Remove `TerminalBoot` component from the initial load sequence.
