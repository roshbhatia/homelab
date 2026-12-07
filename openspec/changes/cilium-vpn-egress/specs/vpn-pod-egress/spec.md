## ADDED Requirements

### Requirement: Pods opt-in to VPN egress via label
The system SHALL route all internet-bound egress from pods labeled `egress: vpn` through the ProtonVPN WireGuard tunnel. Pods without this label SHALL use the default host route.

#### Scenario: Labeled pod egress exits via ProtonVPN
- **WHEN** a pod with label `egress: vpn` initiates an outbound connection to a public IP
- **THEN** the connection exits the host via the `wg0` WireGuard interface and the source IP observed externally is the ProtonVPN server IP

#### Scenario: Unlabeled pod egress is unaffected
- **WHEN** a pod without label `egress: vpn` initiates an outbound connection
- **THEN** the connection exits via the host's default route (eth0), not through `wg0`

### Requirement: Cluster-internal and LAN traffic bypasses the tunnel
The VPN egress policy SHALL exclude cluster-internal CIDRs and the LAN subnet from WireGuard routing, so Tailscale proxy ingress, inter-pod traffic, and node-local communication are unaffected.

#### Scenario: Reply traffic to Tailscale proxy is not tunneled
- **WHEN** a Tailscale proxy pod forwards an inbound request to a VPN-labeled app pod
- **THEN** the app pod's reply routes back through the CNI to the proxy pod's cluster IP, not through `wg0`

#### Scenario: Prometheus scraping works for VPN pods
- **WHEN** Prometheus scrapes a metrics endpoint on a VPN-labeled pod
- **THEN** the scrape succeeds and the traffic does not traverse the WireGuard tunnel

### Requirement: WireGuard tunnel provisioned at host level
The ProtonVPN WireGuard tunnel SHALL be configured as a persistent systemd service on the __HOMELAB_SITE_SITE_HOST_3__ host, running independently of Kubernetes.

#### Scenario: Tunnel survives pod restarts
- **WHEN** a VPN-labeled pod is deleted and recreated
- **THEN** the new pod's egress routes through the existing `wg0` tunnel without any manual intervention

#### Scenario: Tunnel starts on boot
- **WHEN** __HOMELAB_SITE_SITE_HOST_3__ reboots
- **THEN** `wg-quick@wg0.service` starts automatically before k0s and Cilium initialize

### Requirement: WireGuard config sourced from 1Password
The WireGuard private key and config SHALL be retrieved from 1Password via the `op` CLI at Ansible provision time and written to `/etc/wireguard/wg0.conf` with mode 0600. The config SHALL NOT be committed to the git repository.

#### Scenario: Provisioning succeeds with authenticated op CLI
- **WHEN** the wireguard Ansible playbook runs with an authenticated `op` CLI session
- **THEN** `/etc/wireguard/wg0.conf` is created with the correct content and `wg-quick@wg0` is active

#### Scenario: Provisioning fails gracefully without op auth
- **WHEN** the wireguard Ansible playbook runs without an authenticated `op` CLI session
- **THEN** the playbook fails with a clear error before writing any files

### Requirement: Egress policy managed via GitOps
The `CiliumEgressGatewayPolicy` and node label SHALL be declared as Kubernetes manifests in the homelab git repository and reconciled by ArgoCD.

#### Scenario: Policy applied after cluster recreation
- **WHEN** the cluster is recreated and ArgoCD reconciles
- **THEN** the `CiliumEgressGatewayPolicy` is applied and VPN-labeled pods route egress correctly without manual kubectl commands

### Requirement: slskd and qbittorrent opt-in to VPN egress
The `slskd` and `qbittorrent` pods SHALL carry the `egress: vpn` label so their traffic routes through ProtonVPN by default.

#### Scenario: slskd connects to Soulseek network via VPN
- **WHEN** slskd is running and connects to the Soulseek network
- **THEN** the connection originates from the ProtonVPN server IP, not the home IP

#### Scenario: qbittorrent tracker and peer connections via VPN
- **WHEN** qbittorrent connects to trackers or peers
- **THEN** those connections originate from the ProtonVPN server IP, not the home IP
