## Context

The homelab runs a single-node k0s cluster on Ubuntu (__HOMELAB_SITE_SITE_HOST_3__, __HOMELAB_SITE_LAN_ADDRESS_9__) using Calico VXLAN as the CNI. All service ingress is handled by the Tailscale Operator, which creates per-Ingress proxy pods that forward cluster-internal traffic to app services via ClusterIP. Pod egress currently flows through the host's default route with no VPN or per-pod routing. There are no VMs today.

The second host (arrakis, NixOS) already advertises `arrakis.local` via mDNS. __HOMELAB_SITE_SITE_HOST_3__ has no equivalent.

The ProtonVPN WireGuard config (`wg-CH-525.conf`) is stored in 1Password under the `homelab.protonvpn` item. The homelab already uses the 1Password Secrets Operator for in-cluster secret management and `op` CLI for Ansible-time secret retrieval.

## Goals / Non-Goals

**Goals:**
- __HOMELAB_SITE_SITE_HOST_3__ resolves as `__HOMELAB_SITE_SITE_HOST_3__.local` on the LAN via mDNS
- slskd and qbittorrent pods route all internet-bound egress through ProtonVPN WireGuard
- KubeVirt VMs can be defined and managed as Kubernetes resources (VirtualMachine CRDs)
- VMs use the same `egress: vpn` opt-in label pattern as pods
- Opt-in model: any pod or VM labeled `egress: vpn` routes through the tunnel
- Tailscale ingress path remains unaffected
- LAN and cluster-internal traffic bypasses the tunnel
- WireGuard config sourced from 1Password at provision time, not stored in git

**Non-Goals:**
- Per-destination routing within VPN pods (all internet traffic goes through ProtonVPN)
- DNS-over-VPN / preventing DNS leaks (out of scope for now)
- Multi-node Cilium (single node; no clustermesh, no BGP)
- Live VM migration (single node; no shared RWX storage)
- Hubble observability (can be enabled later)
- Secondary VM NICs / Multus (not needed for initial setup)

## Decisions

### D1: Cilium over Calico

**Decision**: Replace Calico with Cilium as the k0s CNI.

**Rationale**: Cilium's `CiliumEgressGatewayPolicy` provides first-class per-pod/per-VM egress routing via BPF. It SNATs matching pods' traffic to a specified egress IP (the WireGuard interface), transparently to the application. No sidecars, no per-pod config, opt-in via a single label. Calico has no equivalent egress redirection primitive. Cilium also has first-class KubeVirt integration (documented by Isovalent).

**Alternatives considered**:
- *Gluetun sidecar per pod*: Works but duplicates config, no shared WireGuard state.
- *Node-level iptables MARK + policy routing*: Fragile, not Kubernetes-aware.

### D2: Cilium Helm values — KubeVirt-compatible configuration

**Decision**: Cilium must be configured with these flags for KubeVirt compatibility:

```yaml
socketLB:
  hostNamespaceOnly: true   # VMs cannot reach cluster services without this
                            # (Cilium socket-LB bypasses NAT in pod namespace)
mtu: 1390                   # VXLAN adds ~50b, WireGuard adds ~60b overhead
                            # Without this, large TCP flows from VMs silently stall
                            # (cilium/cilium#38828)
kubeProxyReplacement: true
egressGateway:
  enabled: true
# explicitly avoid:
# datapathMode: netkit      (breaks VM MAC addressing, cilium#37265)
# routingMode: native       (conflicts with masquerade binding mode, cilium#32026)
```

**Rationale**: Three separate upstream Cilium issues affect KubeVirt VMs without these flags. The MTU value of 1390 accounts for both VXLAN encapsulation and WireGuard overhead on the same interface.

### D3: KubeVirt network binding — passt

**Decision**: All VMs use `passt` network binding mode.

**Rationale**: Passt is a user-space network stack that runs as a sidecar in the virt-launcher pod. It does not use kernel bridges or iptables inside the pod, meaning it has zero conflict with Cilium's eBPF datapath. The alternatives:
- *masquerade*: Uses in-pod iptables NAT which conflicts with Cilium's eBPF Host-Routing (cilium#32026). Requires `bpf-host-routing` to be disabled.
- *bridge*: L2 bridge inside the pod; Cilium loses packet tracking at the bridge boundary. Also blocks live migration.

Passt traffic exits the pod through `eth0` cleanly, so `CiliumEgressGatewayPolicy` applies to VM traffic identically to regular pod traffic.

### D4: WireGuard at host level, not in-cluster

**Decision**: ProtonVPN WireGuard runs as `wg-quick@wg0.service` on the host, provisioned via Ansible. Cilium routes pod/VM egress to `wg0`; the tunnel itself is opaque to Kubernetes.

**Rationale**: The WireGuard config contains private keys and must exist before pods start. Putting it in a pod creates a chicken-and-egg problem with CNI readiness. The host-level interface is stable, persists across pod and VM restarts, and keeps the secret out of etcd.

### D5: 1Password CLI (`op`) for WireGuard config retrieval

**Decision**: Ansible fetches the WireGuard config at provision time via `op read`, templates it to `/etc/wireguard/wg0.conf` (mode 0600), and does not commit it to git.

**Rationale**: Consistent with how other secrets are handled in this homelab. The `op` CLI is already available on the Ansible control machine (Mac). Avoids storing WireGuard private keys in Ansible Vault or git.

### D6: Cluster recreation for CNI migration

**Decision**: Migrate via `k0s stop → k0s reset → update config → k0s start → install Cilium`. No live CNI migration.

**Rationale**: Single-node cluster. All persistent data is on hostPath volumes under `/storage/services/`. ArgoCD recreates all workloads from Git. Live CNI migration carries significant risk with no benefit on a single node.

### D7: Egress policy excludes cluster and LAN CIDRs

**Decision**: `CiliumEgressGatewayPolicy` sets `excludedCIDRs` for pod CIDR (10.244.0.0/16), service CIDR (10.96.0.0/12), and LAN (__HOMELAB_SITE_LAN_ADDRESS_1__/24).

**Rationale**: Without exclusions, reply traffic from app pods to Tailscale proxy pods (cluster IPs) would route through WireGuard and break. LAN exclusion ensures Prometheus scraping, node access, and other local traffic remain unaffected.

### D8: Cilium installed via ArgoCD at sync-wave -1; KubeVirt at wave 1

**Decision**: `manifests/cilium/` at wave -1, `manifests/kubevirt/` at wave 1, `manifests/vpn-egress/` at wave 3.

**Rationale**: Cilium must be running before any other pods can schedule. KubeVirt must be running before any VMs can be defined. vpn-egress policy can apply once Cilium's egress gateway feature is active. This ordering keeps everything in GitOps.

### D9: KubeVirt storage — CDI + hostpath-provisioner-operator

**Decision**: Install CDI (Containerized Data Importer) and KubeVirt's `hostpath-provisioner-operator` as part of the KubeVirt app.

**Rationale**: CDI handles importing cloud images/ISOs into PVCs via `DataVolume` resources and is the standard interface for VM disk management. The KubeVirt hostpath-provisioner is the KubeVirt-native dynamic PVC provisioner for single-node setups — it understands KubeVirt's scheduling requirements and uses `volumeBindingMode: WaitForFirstConsumer`. This avoids manually managing hostPath volumes for each VM disk.

VM disks are stored under `/storage/services/kubevirt/` on the host, consistent with the existing hostPath pattern.

### D10: k0s kubelet path symlink for KubeVirt

**Decision**: An Ansible pre-requisite task creates `ln -s /var/lib/k0s/kubelet /var/lib/kubelet` on __HOMELAB_SITE_SITE_HOST_3__ before KubeVirt is deployed.

**Rationale**: KubeVirt hardcodes `/var/lib/kubelet` internally (kubevirt/kubevirt#5913, k0sproject/k0s#1842). k0s installs kubelet at `/var/lib/k0s/kubelet`. Without the symlink, KubeVirt fails to find pod volume mounts silently. Neither project has merged a fix upstream as of 2026; the symlink is the standard workaround.

## Risks / Trade-offs

- **Cluster downtime during migration** → Mitigation: ~15–20min; data on hostPath is safe.
- **wg0 failure blocks VPN pod/VM egress** → Accepted: kill-switch behavior is desirable for slskd/qbittorrent/VMs — privacy over availability.
- **MTU miscalculation stalls large VM TCP flows** → Mitigation: set `mtu: 1390` in Cilium Helm values (cilium#38828 is an active upstream bug; the manual MTU is the current workaround).
- **passt sidecar adds CPU overhead** → Acceptable for homelab scale; passt is lightweight in practice.
- **KubeVirt + k0s VM pod stuck in Terminating** → Known race (k0s#4417); resolve with `kubectl delete pod --force` if encountered.
- **op CLI session at Ansible run time** → Mitigation: pre-task validates `op whoami` before proceeding.
- **__HOMELAB_SITE_SITE_HOST_3__ hardware virtualization** → Must verify `/dev/kvm` exists and `vmx`/`svm` is in `/proc/cpuinfo` before deploying KubeVirt. If absent, set `useEmulation: true` (software only, slow).

## Migration Plan

1. **Pre-migration**: verify `/storage/services/` data is intact, confirm `op` CLI is authenticated, check `/dev/kvm` on __HOMELAB_SITE_SITE_HOST_3__
2. Run `00-system/09-avahi.yaml` (independent, zero risk)
3. On __HOMELAB_SITE_SITE_HOST_3__: `sudo k0s stop && sudo k0s reset`
4. Run updated `01-k0s/01-k0s-install.yaml` (Cilium k0s config)
5. Run `01-k0s/03-wireguard.yaml` (provision wg0)
6. Run `01-k0s/04-kubevirt-prereqs.yaml` (KVM packages + kubelet symlink)
7. Bootstrap ArgoCD (existing `02-k8s` playbook)
8. ArgoCD wave -1: Cilium installs → CNI ready
9. ArgoCD wave 0: 1Password operator, Tailscale operator
10. ArgoCD wave 1: KubeVirt + CDI + hostpath-provisioner
11. ArgoCD wave 3: vpn-egress policy
12. ArgoCD wave 4+: all apps reconcile
13. Verify: `cilium status`, `ping __HOMELAB_SITE_SITE_HOST_3__.local`, check slskd egress IP, test VM creation

**Rollback**: revert k0s config to `provider: calico`, repeat steps 3–7 without KubeVirt playbook. No data to restore.

## Open Questions

- What is the `Address` field in `wg-CH-525.conf`? This becomes the `egressIP` in the CiliumEgressGatewayPolicy. Need to confirm it's stable for the chosen server config.
- Does __HOMELAB_SITE_SITE_HOST_3__ have hardware virtualization (`/dev/kvm`)? If it is a bare-metal machine (likely), yes. If it is itself a VM (e.g., Proxmox guest), nested virt must be enabled on the hypervisor.
- Should Hubble be enabled at install time? Easy to add; deferring to keep initial scope tight.
