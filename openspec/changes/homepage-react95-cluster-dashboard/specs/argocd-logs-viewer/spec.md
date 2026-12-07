## ADDED Requirements

### Requirement: Application Event Logs Display
The dashboard SHALL display ArgoCD application event logs, showing operations history (syncs, refreshes, errors) with timestamps and details.

#### Scenario: User opens logs window
- **WHEN** user selects an application and clicks "View Logs"
- **THEN** a window displays a scrollable list of recent events ordered by timestamp (newest first), showing operation type, status, and timestamp

#### Scenario: Logs include operation details
- **WHEN** logs are displayed
- **THEN** each log entry shows: operation type (Sync/Refresh/GetManifests/etc.), status (Success/Error), start time, duration, and summary message

#### Scenario: User scrolls through logs
- **WHEN** logs list is long
- **THEN** user can scroll to view older events, with a "Load More" button to fetch additional history if supported

### Requirement: Log Filtering and Search
The dashboard SHALL allow filtering logs by operation type and status, and searching logs by text.

#### Scenario: User filters logs by operation type
- **WHEN** user selects a filter for operation type (Sync, Refresh, GetManifests, etc.)
- **THEN** the log list displays only entries matching the selected type(s)

#### Scenario: User filters logs by status
- **WHEN** user selects a status filter (Success, Error, In Progress)
- **THEN** the log list shows only entries with matching status

#### Scenario: User searches logs by text
- **WHEN** user enters text in a search box
- **THEN** the log list filters to show only entries whose message contains the search text (case-insensitive)

### Requirement: Detailed Log Entry View
The dashboard SHALL allow expanding a log entry to see full details, including complete error messages and operation output.

#### Scenario: User expands a log entry
- **WHEN** user clicks a log entry
- **THEN** a detail panel appears showing the full entry: complete message, error details (if failed), operation parameters, and related resources

#### Scenario: Log detail shows error traces
- **WHEN** a log entry is for a failed operation
- **THEN** the detail panel displays the full error message or stack trace, if available from ArgoCD

### Requirement: Resource-Specific Logs
The dashboard SHALL allow viewing logs for operations on specific resources (not just application-level events).

#### Scenario: User views resource operation logs
- **WHEN** user selects a resource in the tree and clicks "View Logs"
- **THEN** the logs window displays events related to that specific resource (sync attempts, reconciliation, etc.)

#### Scenario: Resource logs are filtered automatically
- **WHEN** viewing resource-specific logs
- **THEN** the logs are pre-filtered to show only operations that affected that resource

### Requirement: Auto-Refresh Logs
The dashboard SHALL periodically refresh the log list to show new events without user action.

#### Scenario: New logs appear automatically
- **WHEN** a new operation completes on the application
- **THEN** the log list updates automatically (within 5 seconds) to show the new entry

#### Scenario: User can toggle auto-refresh
- **WHEN** the logs window is displayed
- **THEN** an auto-refresh toggle allows user to pause/resume automatic updates if they want to read old logs without disruption
