## ADDED Requirements

### Requirement: Imperative Terminal Handle
The `Terminal` component SHALL expose an imperative handle to allow other components to send input to the buffer.

#### Scenario: Sending a command
- **WHEN** a function is called on the terminal handle with a string
- **THEN** the string is written to the xterm.js buffer as if typed by the user.

### Requirement: Contextual Action Buttons
The `ServiceDirectory` SHALL provide buttons to trigger common terminal actions for a specific service.

#### Scenario: Streaming logs
- **WHEN** a user clicks the "LOGS" action for a service
- **THEN** the terminal executes `kubectl logs -f [service_name]`.
