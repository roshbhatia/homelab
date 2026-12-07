## ADDED Requirements

### Requirement: Glance deployed as Kubernetes workload
Glance SHALL be deployed as a Deployment in the `glance` namespace with a ConfigMap-backed `glance.yml`, a Service on port 8080, and a Tailscale Ingress at `glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`.

#### Scenario: Glance pod starts and serves dashboard
- **WHEN** ArgoCD syncs the `glance` Application
- **THEN** a pod in namespace `glance` reaches Running state and serves HTTP on port 8080

#### Scenario: Tailscale ingress routes traffic
- **WHEN** a Tailscale-authenticated user navigates to `https://glance.__HOMELAB_SITE_TAILNET_DOMAIN_2__`
- **THEN** the Glance dashboard loads with Catppuccin Frappe theme applied

### Requirement: Catppuccin Frappe theme
Glance SHALL use Catppuccin Frappe color values: background `229 19 23`, primary `277 59 76`, positive `96 44 68`, negative `359 68 71`, contrast-multiplier `1.2`.

#### Scenario: Theme applied across all pages
- **WHEN** any page of the dashboard is loaded
- **THEN** the background, accent, and status colors match Catppuccin Frappe

### Requirement: Multi-page layout
The dashboard SHALL have exactly 4 pages: Home, Feed, System, GitHub. Each page SHALL contain only the widgets defined for that page in design.md.

#### Scenario: Page navigation
- **WHEN** a user clicks a page tab
- **THEN** only that page's widgets are visible

### Requirement: Home page widgets
The Home page SHALL contain: __HOMELAB_SITE_SITE_HOST_1__ ASCII art (custom HTML widget), service bookmarks (all homelab services), Uptime Kuma status widget, and Tailscale devices widget.

#### Scenario: ASCII art rendered
- **WHEN** the Home page loads
- **THEN** the __HOMELAB_SITE_SITE_HOST_1__ planet ASCII art from the original homepage is visible

#### Scenario: Service bookmarks present
- **WHEN** the Home page loads
- **THEN** links to ArgoCD, Audiobookshelf, Calibre Web, Glances, Immich, Lidarr, Navidrome, Podgrab, qBittorrent, Readarr, slskd, and Uptime Kuma are visible

### Requirement: Feed page widgets
The Feed page SHALL contain: Hacker News, Lobsters, Trending Bluesky News, Trending Mastodon Links, and XKCD widgets.

#### Scenario: HN and Lobsters feeds load
- **WHEN** the Feed page loads
- **THEN** recent Hacker News and Lobsters posts are displayed

### Requirement: System page widgets
The System page SHALL contain: Glances system monitor iframe, Air Quality (WAQI), and Weather 7-day widgets.

#### Scenario: Glances iframe loads
- **WHEN** the System page loads
- **THEN** an iframe embedding `https://glances.__HOMELAB_SITE_TAILNET_DOMAIN_2__` is visible

### Requirement: GitHub page widgets
The GitHub page SHALL contain: glance-github-graph contribution graph for `roshbhatia`, and NBA Scores widget.

#### Scenario: GitHub graph renders
- **WHEN** the GitHub page loads
- **THEN** a GitHub contribution graph for user `roshbhatia` is rendered via the extension widget

### Requirement: Secrets injected via 1Password
Glance SHALL read `TAILSCALE_API_KEY` and `WAQI_TOKEN` from Kubernetes Secrets backed by OnePasswordItem CRs (`glance-tailscale-secret`, `glance-waqi-secret`) in the `glance` namespace.

#### Scenario: Tailscale widget authenticates
- **WHEN** Glance starts with `TAILSCALE_API_KEY` set from secret
- **THEN** the Tailscale devices widget fetches and displays the tailnet device list

### Requirement: ConfigMap hot-reload
When the `glance-config` ConfigMap is updated, Glance SHALL reload its configuration without a pod restart.

#### Scenario: Config update applied live
- **WHEN** the ConfigMap is updated and projected into the pod
- **THEN** Glance reloads the new config within 60 seconds without restarting
