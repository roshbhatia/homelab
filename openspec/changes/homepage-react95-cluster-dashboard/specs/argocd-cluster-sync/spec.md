## ADDED Requirements

### Requirement: Manual Application Synchronization
The dashboard SHALL allow users to manually trigger a sync operation on ArgoCD applications, applying pending changes from Git.

#### Scenario: User initiates manual sync
- **WHEN** user selects an application and clicks "Sync" button
- **THEN** the system calls ArgoCD sync API and displays a loading indicator until sync completes

#### Scenario: Sync completion is confirmed
- **WHEN** a sync operation completes
- **THEN** the application status updates to reflect the latest sync result (success or failure), and a confirmation message appears

#### Scenario: Sync fails with error message
- **WHEN** a sync operation encounters an error
- **THEN** an error modal appears showing the failure reason, and the user can dismiss or retry

### Requirement: Force Synchronization
The dashboard SHALL allow users to perform a force sync, bypassing normal ArgoCD logic to ensure all resources are updated.

#### Scenario: User triggers force sync
- **WHEN** user selects an application and clicks "Force Sync" button (secondary option)
- **THEN** the system calls ArgoCD force sync API with appropriate flags

#### Scenario: Force sync warning is shown
- **WHEN** user attempts force sync
- **THEN** a confirmation dialog appears warning that this may cause disruption, and user must confirm to proceed

### Requirement: Hard and Soft Refresh
The dashboard SHALL support both soft (metadata only) and hard (complete reconciliation) refresh operations on applications.

#### Scenario: User performs soft refresh
- **WHEN** user selects an application and clicks "Refresh"
- **THEN** the system refreshes the application state without a full reconciliation

#### Scenario: User performs hard refresh
- **WHEN** user selects an application and clicks "Hard Refresh" (advanced option)
- **THEN** the system triggers a complete reconciliation, reloading all resource definitions from Git and the cluster

### Requirement: Resource-Level Sync Operations
The dashboard SHALL allow syncing specific resources within an application (not just the entire application).

#### Scenario: User syncs specific resource
- **WHEN** user navigates to the resource tree, selects a resource, and clicks "Sync"
- **THEN** the system syncs only that resource, leaving other application resources unchanged

#### Scenario: Resource sync is tracked separately
- **WHEN** a resource-level sync completes
- **THEN** the dashboard shows the result for that specific resource in the tree view

### Requirement: Sync Status Polling
The dashboard SHALL continuously poll ArgoCD to display current sync status, update automatically when status changes.

#### Scenario: Application status updates automatically
- **WHEN** an application's sync status changes (e.g., due to auto-sync or external operation)
- **THEN** the dashboard detects the change within 10 seconds and reflects it in the UI without user action

#### Scenario: Last update timestamp is shown
- **WHEN** sync status is displayed
- **THEN** a "Last refreshed" timestamp appears, showing when the dashboard last polled ArgoCD
