## ADDED Requirements

### Requirement: Command Palette Trigger
The system SHALL open a command palette modal when user presses Cmd+K (Mac) or Ctrl+K (Windows/Linux).

#### Scenario: Keyboard shortcut
- **WHEN** user presses Cmd+K (or Ctrl+K on Windows)
- **THEN** the command palette modal opens with an input field focused

#### Scenario: Escape to close
- **WHEN** the command palette is open and user presses Escape
- **THEN** the modal closes and focus returns to previous element

#### Scenario: Click outside to close
- **WHEN** the command palette is open and user clicks outside the modal
- **THEN** the modal closes

### Requirement: Command Search and Filtering
The system SHALL filter available commands based on user input with fuzzy or substring matching.

#### Scenario: Command filtering
- **WHEN** user types "refresh" in the palette
- **THEN** the palette shows only commands matching "refresh" (e.g., "Refresh Dashboard")

#### Scenario: Partial matching
- **WHEN** user types "ref"
- **THEN** commands containing "ref" are shown

#### Scenario: Empty results
- **WHEN** user types text that matches no commands
- **THEN** the palette displays "No commands found"

### Requirement: Command Selection and Execution
The system SHALL allow users to select and execute commands using keyboard or mouse.

#### Scenario: Keyboard selection
- **WHEN** command palette is open and user presses arrow keys
- **THEN** commands are highlighted sequentially; pressing Enter executes the selected command

#### Scenario: Mouse selection
- **WHEN** user hovers and clicks a command
- **THEN** the command executes immediately

#### Scenario: Command callback
- **WHEN** a command is executed
- **THEN** the associated callback function is invoked with the command name

### Requirement: Command Categories and Icons
The system SHALL organize commands with icons and categories for easy scanning.

#### Scenario: Icon display
- **WHEN** rendering the command palette
- **THEN** each command displays with an associated icon (e.g., 🔄 for Refresh, ⚠️ for Alerts)

#### Scenario: Command grouping
- **WHEN** multiple commands exist
- **THEN** they are visually grouped by category or type

### Requirement: Command Hints and Help
The system SHALL provide help text and keyboard hints to guide users.

#### Scenario: Hint display
- **WHEN** the command palette is open
- **THEN** a hint text displays (e.g., "Press ESC to close", "Arrow keys to navigate")

#### Scenario: No hover delay
- **WHEN** user hovers over a command
- **THEN** the command highlights immediately without delay

### Requirement: Recent Commands
The system SHALL track and prioritize recently executed commands.

#### Scenario: Recent commands first
- **WHEN** the command palette opens with empty input
- **THEN** recently used commands appear at the top of the list

#### Scenario: Frequency-based sorting
- **WHEN** multiple commands exist
- **THEN** frequently used commands rank higher in search results
