## MODIFIED Requirements

### Requirement: Interactive Terminal Access
The terminal SHALL allow full interactive write access to the host bridge.

#### Scenario: Typing in terminal
- **WHEN** a user types in the xterm.js buffer
- **THEN** characters are transmitted to the `ttyd` bridge.
- **AND** the host shell processes and returns the input.
