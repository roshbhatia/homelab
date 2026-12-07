## Why

The homelab's k0s cluster currently uses Calico as the CNI with no VPN egress routing and no VM management capability. Replacing Calico with Cilium unlocks `CiliumEgressGatewayPolicy` for selective per-pod/per-VM egress through ProtonVPN WireGuard. Adding KubeVirt turns the cluster into a unified platform for both containerized workloads and VMs, with the same GitOps-managed networking model. The same change also adds mDNS advertisement for the host, consistent with how `arrakis.local` already works on the NixOS machine.

## What Changes

- **Ansible**: new `00-system/09-avahi.yaml` playbook installs and enables `avahi-daemon` on __HOMELAB_SITE_SITE_HOST_3__, advertising `__HOMELAB_SITE_SITE_HOST_3__.local` via mDNS
- **Ansible**: new `01-k0s/03-wireguard.yaml` playbook provisions the ProtonVPN WireGuard config from 1Password onto the host and enables `wg-quick@wg0.service`
- **Ansible**: new `01-k0s/04-kubevirt-prereqs.yaml` playbook installs KVM packages, checks `/dev/kvm`, and creates the `/var/lib/kubelet → /var/lib/k0s/kubelet` symlink
- **Ansible**: `01-k0s/01-k0s-install.yaml` updated — k0s config changes from `provider: calico` to `provider: custom`, kube-proxy disabled
- **k8s manifest**: new `manifests/cilium/` ArgoCD app deploying Cilium via Helm at sync-wave -1 with KubeVirt-compatible flags
- **k8s manifest**: new `manifests/vpn-egress/` containing a `CiliumEgressGatewayPolicy` and node label
- **k8s manifest**: new `manifests/kubevirt/` ArgoCD app deploying KubeVirt operator + CDI + hostpath-provisioner-operator at sync-wave 1
- **k8s manifests**: `slskd` and `qbittorrent` deployments gain label `egress: vpn`
- **BREAKING**: cluster recreation required (k0s reset); ~15–20min downtime, no data loss

## Capabilities

### New Capabilities

- `mdns-host-advertisement`: __HOMELAB_SITE_SITE_HOST_3__ advertises itself as `__HOMELAB_SITE_SITE_HOST_3__.local` on the LAN via avahi/mDNS
- `vpn-pod-egress`: pods and VMs labeled `egress: vpn` route all internet-bound traffic through a ProtonVPN WireGuard tunnel at the node level; cluster-internal and LAN traffic bypasses the tunnel; Tailscale ingress is unaffected
- `kubevirt-vms`: KubeVirt is installed on the cluster, enabling QEMU/KVM virtual machines to be managed as Kubernetes resources; VMs use passt network binding and can opt-in to VPN egress using the same label pattern as pods; CDI enables DataVolume-based disk image import; KubeVirt hostpath-provisioner provides dynamic PVC provisioning on the single node

### Modified Capabilities

## Impact

- **CNI**: Calico replaced by Cilium; requires cluster recreation via `k0s reset`
- **Host networking**: new `wg0` WireGuard interface alongside `tailscale0` and `eth0`; Cilium MTU tuned to 1390 for VXLAN + WireGuard overhead
- **Host packages**: `qemu-kvm`, `libvirt-daemon-system`, `wireguard-tools`, `avahi-daemon` added via Ansible
- **Host symlink**: `/var/lib/kubelet` → `/var/lib/k0s/kubelet` required for KubeVirt
- **ArgoCD apps**: `cilium` (wave -1), `kubevirt` (wave 1), `vpn-egress` (wave 3) added; ordering is critical
- **slskd, qbittorrent**: `egress: vpn` label added, no other manifest changes
- **Tailscale ingress**: unaffected — proxy pods use cluster IPs excluded from egress policy
