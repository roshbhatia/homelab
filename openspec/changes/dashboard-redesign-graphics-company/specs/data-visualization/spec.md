## ADDED Requirements

### Requirement: Dashboard displays system metrics in high-contrast cards
The dashboard SHALL present infrastructure data using high-contrast, minimal design cards. Each metric display SHALL show:
- A **label** (system name or metric type)
- A **value** (current state or number)
- A **status indicator** (color-coded: healthy, warning, critical)
- Optional **trend** (up/down arrow or percentage change)
- Optional **context** (timestamp, unit, or additional detail)

All text SHALL be rendered in IoskeleyMono font with black-metal colors.

#### Scenario: System health card displays correctly
- **WHEN** a metric card is rendered for CPU usage with value "45%" and status "healthy"
- **THEN** it displays label, green/teal status indicator, value, and optional trend (if available)

#### Scenario: Warning state is visually distinct
- **WHEN** a metric card shows a warning status (e.g., disk usage 80%)
- **THEN** the status indicator color changes to the warning color (#a06666) and is clearly distinguishable from healthy

#### Scenario: Critical state demands attention
- **WHEN** a metric card shows critical status (e.g., service down)
- **THEN** the status indicator is bright enough to stand out against black background, and critical color (#dd9999) is applied

### Requirement: Dashboard supports tabular data display
The dashboard SHALL display system logs, events, or structured data in table format. Tables SHALL:
- Show headers clearly separated from data
- Use alternating row backgrounds for readability (#000000 and #121212)
- Support horizontal scrolling on small screens or collapse to card view
- Display status badges inline (not separate columns when possible)

#### Scenario: Event log table displays correctly
- **WHEN** a table of system events is rendered with columns [Time, Service, Event, Status]
- **THEN** headers are visible, rows alternate background, and status column shows colored badges

#### Scenario: Table is responsive
- **WHEN** a table is rendered on a screen smaller than 768px
- **THEN** it either switches to a single-column card layout or becomes horizontally scrollable with sticky headers

### Requirement: Status indicators use semantic colors
Status indicators (badges, dots, or bars) SHALL use the defined status color palette:
- **Healthy** (#5f8787): green-teal for normal operation
- **Warning** (#a06666): muted red for elevated concern
- **Critical** (#dd9999): brighter red for urgent issues
- **Unknown** (#808080): gray for undefined state

Text accompanying indicators SHALL remain readable over all status colors (prefer white or light gray text).

#### Scenario: Status badge is readable with any status
- **WHEN** a status badge renders with text "HEALTHY", "WARNING", or "CRITICAL"
- **THEN** the text color is #c1c1c1 (primary text) and remains readable over the status background

### Requirement: Progress and utilization are displayed clearly
For metrics representing utilization or progress (e.g., disk usage, memory, pod CPU), the dashboard SHALL display:
- A **progress bar** or **gauge** showing percentage filled
- **Numeric value** (e.g., "45 / 100 GB")
- **Status color** based on thresholds (healthy if <70%, warning if 70-85%, critical if >85%)

#### Scenario: Disk usage shows progress bar
- **WHEN** displaying disk usage of 65GB / 100GB
- **THEN** a progress bar fills 65% with healthy status color, showing the numeric value and percentage

#### Scenario: Memory utilization changes color based on threshold
- **WHEN** memory usage rises from 50% (healthy) to 75% (warning)
- **THEN** the progress bar and status indicator color change from healthy to warning without page reload

### Requirement: Time-series data (if applicable) uses minimal visualization
If the dashboard displays time-series data (e.g., historical metrics), it SHALL use:
- **Sparklines**: small, inline line/area charts (width: 100px, height: 30px) showing trend
- **Line chart**: simple chart library (recharts or visx) with minimal styling, grid lines matching black-metal palette
- **No animations** on chart load (static rendering for clarity)
- **Tooltips** showing exact values on hover (simple text overlay, not a complex popup)

#### Scenario: Sparkline shows trend
- **WHEN** a metric card displays CPU usage over the last hour
- **THEN** a small sparkline is rendered inline showing the trend (flat, rising, falling)

#### Scenario: Chart uses black-metal colors
- **WHEN** a line chart is rendered for a metric
- **THEN** the line is a readable color (#c1c1c1 or accent color), grid lines are #222222, and background is #000000

### Requirement: Empty states and missing data are handled gracefully
When data is unavailable or loading, the dashboard SHALL display:
- **Loading state**: text "Loading..." or a simple spinner
- **Error state**: error message in readable color, with optional "Retry" button
- **No data**: "No data available" message, not blank space or error

#### Scenario: Loading state is shown
- **WHEN** dashboard is fetching metrics on initial load
- **THEN** a "Loading..." message or loading indicator is displayed in card placeholders

#### Scenario: Error is communicated clearly
- **WHEN** a metric fails to load
- **THEN** the card displays an error message (e.g., "Failed to load. Retry?") in red, with optional retry action

### Requirement: Metric updates reflect in real-time or on refresh
Dashboard data SHALL refresh automatically or on user request:
- **Auto-refresh**: fetch new data every 30-60 seconds (configurable)
- **Manual refresh**: "Refresh" button visible, triggered on click
- **Updates are non-destructive**: user interactions (scroll, expanded panels) are preserved during refresh

#### Scenario: Metrics refresh every minute
- **WHEN** dashboard is open and idle
- **THEN** metrics refresh automatically without disrupting user interaction

#### Scenario: Manual refresh updates all cards
- **WHEN** user clicks "Refresh" button
- **THEN** all cards fetch latest data and update display
