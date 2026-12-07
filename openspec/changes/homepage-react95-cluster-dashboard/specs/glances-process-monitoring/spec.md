## ADDED Requirements

### Requirement: Process List Display
The dashboard SHALL display running processes from Glances, showing process name, PID, CPU usage, memory usage, and status.

#### Scenario: Process window shows top processes
- **WHEN** the Processes window is opened
- **THEN** a list displays the top processes sorted by CPU or memory usage (configurable), showing PID, name, CPU %, memory %, and status

#### Scenario: User sorts processes by different metrics
- **WHEN** user clicks a column header (CPU, Memory, Name, PID)
- **THEN** the process list is sorted by that column in ascending or descending order

#### Scenario: Process list updates automatically
- **WHEN** the Processes window is open
- **THEN** the list updates every 5 seconds to reflect current running processes, detecting new processes and terminated ones

### Requirement: Process Details and Resource Usage
The dashboard SHALL allow viewing detailed information about individual processes, including resource consumption and command line arguments.

#### Scenario: User expands process details
- **WHEN** user clicks on a process in the list
- **THEN** a detail panel shows: full command line, working directory, user/group, CPU time, memory (RSS, VMS), file descriptors, and state

#### Scenario: Process metrics are detailed
- **WHEN** process details are displayed
- **THEN** CPU and memory metrics show both current and historical (average) usage if available

### Requirement: Process Filtering and Search
The dashboard SHALL support searching and filtering processes by name, user, status, or resource usage.

#### Scenario: User searches for process by name
- **WHEN** user types in a process search box
- **THEN** the list filters to show only processes whose name or command contains the search text

#### Scenario: User filters processes by resource usage
- **WHEN** user selects a filter (e.g., "CPU > 20%", "Memory > 100MB")
- **THEN** the process list shows only processes matching the filter criteria

#### Scenario: User filters by process user
- **WHEN** user selects a user from a filter dropdown
- **THEN** the list displays only processes running under that user

### Requirement: Host-Level Process Monitoring
The dashboard SHALL display summary statistics about the process landscape (total processes, running vs. sleeping, zombie processes).

#### Scenario: Process summary is visible
- **WHEN** the Processes window is displayed
- **THEN** a header or panel shows total number of processes, running count, sleeping count, and any zombie processes

#### Scenario: User sees context-specific warnings
- **WHEN** there are zombie processes or high process count
- **THEN** a warning icon or message appears alerting the user to potential issues

### Requirement: Process-Level Resource Trend
The dashboard MAY show simple trend indicators (up/down arrows) for CPU and memory usage per process.

#### Scenario: User sees resource trend for a process
- **WHEN** a process has been monitored for multiple refresh cycles
- **THEN** a small indicator (arrow, trend line) shows whether CPU or memory usage is increasing, decreasing, or stable

### Requirement: Integration with Cluster Awareness
The dashboard MAY correlate processes with Kubernetes workloads to enhance context.

#### Scenario: User understands which process runs which service
- **WHEN** viewing a process that corresponds to a Kubernetes pod or service
- **THEN** the process detail links to or hints at the corresponding Kubernetes resource (e.g., "kubelet process for pod foo-abc123")

#### Scenario: Process list shows container context
- **WHEN** the process list is displayed
- **THEN** processes are grouped or annotated by container/pod if they are containerized workloads
