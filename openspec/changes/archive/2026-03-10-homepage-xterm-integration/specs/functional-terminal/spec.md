## ADDED Requirements

### Requirement: Embedded Xterm.js Instance
The application SHALL embed a functional terminal instance using `xterm.js`.

#### Scenario: Interacting with the terminal
- **WHEN** the dashboard is loaded
- **THEN** an `xterm.js` terminal buffer is rendered in the main body.
- **AND** the terminal is styled with Amber/Green phosphor colors.

### Requirement: Host Connection
The terminal SHALL connect to the `__HOMELAB_SITE_SITE_HOST_3__` host via a WebSocket bridge.

#### Scenario: Typing a command
- **WHEN** a user types in the terminal
- **THEN** data is transmitted to the `__HOMELAB_SITE_SITE_HOST_3__` host over WebSocket.
- **AND** the host output is streamed back and rendered in the terminal buffer.
