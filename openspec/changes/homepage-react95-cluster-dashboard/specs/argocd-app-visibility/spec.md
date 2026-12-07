## ADDED Requirements

### Requirement: Application List Display
The dashboard SHALL display all ArgoCD applications with their current status, health, and sync state in a primary window.

#### Scenario: Application list loads on startup
- **WHEN** the dashboard initializes
- **THEN** the ArgoCD applications window displays a list of all applications with their status (Healthy/Degraded/Unknown) and sync state (Synced/OutOfSync/Unknown)

#### Scenario: Applications are sortable and filterable
- **WHEN** user is viewing the application list
- **THEN** user can sort by name, status, or sync state; user can filter by status or sync state

#### Scenario: Application details are visible
- **WHEN** user selects an application from the list
- **THEN** the dashboard shows application metadata including repository, destination cluster, and last sync time

### Requirement: Sync State Indicators
The dashboard SHALL provide clear visual indicators of each application's sync state (synced vs. out-of-sync).

#### Scenario: Synced application shows green indicator
- **WHEN** an application is in sync with its Git source
- **THEN** a green checkmark or status icon appears next to the application name

#### Scenario: Out-of-sync application shows warning
- **WHEN** an application has uncommitted changes in Git or cluster drift
- **THEN** an orange/yellow warning icon appears, and hovering shows what is out of sync

### Requirement: Health Status Display
The dashboard SHALL show application health status (Healthy, Degraded, Unknown) with color-coded indicators.

#### Scenario: Healthy application is clearly marked
- **WHEN** an application's resources are healthy and running
- **THEN** a green health indicator is displayed

#### Scenario: Degraded application triggers visual alert
- **WHEN** an application has unhealthy resources
- **THEN** a red health indicator appears, and user can expand to see which resources are degraded

### Requirement: Diff Viewer
The dashboard SHALL allow users to view the differences between the desired state (Git) and actual state (cluster) for an application.

#### Scenario: User views application diff
- **WHEN** user selects an out-of-sync application and clicks "View Diff"
- **THEN** a diff window appears showing Git version vs. cluster version in side-by-side or unified diff format

#### Scenario: Diff shows resource-level changes
- **WHEN** a diff is displayed
- **THEN** individual resources are shown with their property-level changes (additions, deletions, modifications)

#### Scenario: User can navigate diff by resource
- **WHEN** application has multiple resources out of sync
- **THEN** user can navigate through diffs resource-by-resource, or view all diffs consolidated

### Requirement: Revision and Commit Information
The dashboard SHALL display current revision information, including Git commit hash, author, message, and timestamp.

#### Scenario: Revision details are shown
- **WHEN** user views application details
- **THEN** the current Git revision (commit hash, message, author, timestamp) is displayed for both desired and actual states

### Requirement: Auto-Sync Status
The dashboard SHALL indicate whether auto-sync is enabled for each application and allow viewing auto-sync policy.

#### Scenario: Auto-sync policy is visible
- **WHEN** user views application details
- **THEN** the auto-sync status (enabled/disabled) and policy (e.g., "prune on sync") is displayed
