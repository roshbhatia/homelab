## ADDED Requirements

### Requirement: Prometheus Data Fetching
The application SHALL fetch real-time cluster metrics from the Prometheus API.

#### Scenario: Metrics update
- **WHEN** the dashboard is active
- **THEN** it periodically polls the Prometheus `/api/v1/query` endpoint for CPU, Memory, and Disk usage.
- **AND** updates the UI visualizers with the latest values.

### Requirement: Metric Visualizers
The application SHALL display cluster metrics using high-density brutalist progress bars.

#### Scenario: Displaying usage
- **WHEN** metrics are received
- **THEN** CPU and Memory are displayed as segmented bars (e.g., `[■■■■■□□□] 62%`).
