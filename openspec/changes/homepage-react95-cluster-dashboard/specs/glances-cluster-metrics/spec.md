## ADDED Requirements

### Requirement: CPU and Memory Metrics Display
The dashboard SHALL display current CPU usage, memory usage, and available resources with clear visual indicators (percentages, charts, or gauges).

#### Scenario: Metrics window shows current CPU and memory
- **WHEN** the Metrics window is open
- **THEN** current CPU percentage and memory usage percentage are displayed with color-coded indicators (green for healthy, yellow for warning, red for critical)

#### Scenario: Historical metrics are shown in charts
- **WHEN** the metrics window is displayed
- **THEN** simple line charts show CPU and memory usage over the last 1 hour, updating every 5 seconds

#### Scenario: Threshold alerts are visible
- **WHEN** CPU or memory exceeds a configured threshold (e.g., 80%)
- **THEN** a warning indicator appears, and the taskbar status may also flash or show alert

### Requirement: Disk Usage Metrics
The dashboard SHALL display disk usage for main partitions/volumes, showing space used, available, and utilization percentage.

#### Scenario: Disk usage is displayed per partition
- **WHEN** the metrics window is displayed
- **THEN** a list shows each major disk partition with used space, total space, and percentage used; color-coded by utilization

#### Scenario: User hovers over disk meter
- **WHEN** user hovers over a disk usage bar
- **THEN** a tooltip shows absolute sizes (GB) and detailed utilization breakdown

### Requirement: Network Metrics
The dashboard SHALL display network interface statistics including bytes sent/received, packet counts, and throughput.

#### Scenario: Network stats are shown per interface
- **WHEN** the metrics window displays network metrics
- **THEN** major network interfaces (eth0, lo, etc.) are listed with current throughput (Mbps), total sent/received, and packet statistics

#### Scenario: Real-time throughput is visible
- **WHEN** the metrics window is open
- **THEN** network throughput updates in real-time (every 5 seconds), showing current upload/download rates

### Requirement: Metrics Auto-Refresh
The dashboard SHALL automatically refresh metrics on a regular interval (5 seconds) to keep data current.

#### Scenario: Metrics update automatically
- **WHEN** the metrics window is open
- **THEN** all metrics (CPU, memory, disk, network) update automatically every 5 seconds without user action

#### Scenario: User sees last update time
- **WHEN** metrics are displayed
- **THEN** a timestamp shows when the metrics were last refreshed from Glances API

### Requirement: Metrics History
The dashboard MAY optionally store and display historical metrics data for trend analysis.

#### Scenario: User views metrics history
- **WHEN** user opens a history view (optional feature)
- **THEN** charts display CPU, memory, and disk trends over hours/days if data is available

### Requirement: Metrics Filtering and Detail Views
The dashboard SHALL allow expanding or filtering metrics to focus on specific areas of interest.

#### Scenario: User focuses on CPU metrics
- **WHEN** user clicks on CPU in the metrics view
- **THEN** a detailed CPU panel appears showing per-core usage (if available) and thread details

#### Scenario: User inspects specific disk partition
- **WHEN** user clicks a disk partition in the metrics list
- **THEN** detailed information appears showing inode usage, mount point, and filesystem type
