## 1. mDNS Host Advertisement

- [x] 1.1 Create `ansible/playbooks/00-system/09-avahi.yaml` — install `avahi-daemon`, enable and start the service
- [x] 1.2 Add `09-avahi.yaml` import to `ansible/playbooks/00-system/all.yaml`
- [ ] 1.3 Run the avahi playbook against __HOMELAB_SITE_SITE_HOST_3__ and verify `ping __HOMELAB_SITE_SITE_HOST_3__.local` resolves from another device on the LAN

## 2. Ansible: WireGuard Provisioning Playbook

- [x] 2.1 Create `ansible/playbooks/01-k0s/03-wireguard.yaml` — pre-task validates `op whoami` succeeds before proceeding
- [x] 2.2 Add task to install `wireguard-tools` apt package
- [x] 2.3 Add task to fetch WireGuard config via `op read "op://homelab.protonvpn/wg-CH-525.conf/notesPlain"` and write to `/etc/wireguard/wg0.conf` (mode 0600, owner root)
- [x] 2.4 Add task to enable and start `wg-quick@wg0.service`
- [x] 2.5 Add `03-wireguard.yaml` import to `ansible/playbooks/01-k0s/all.yaml`
- [x] 2.6 Fill in `egressIP` in `manifests/vpn-egress/egress-gateway-policy.yaml` — 10.2.0.2 (from wg-CH-525.conf Address field)

## 3. Ansible: KubeVirt Host Prerequisites

- [x] 3.1 Create `ansible/playbooks/01-k0s/04-kubevirt-prereqs.yaml`
- [x] 3.2 Add task to install `qemu-kvm`, `libvirt-daemon-system`, `libvirt-clients` apt packages
- [x] 3.3 Add task to verify `/dev/kvm` exists (fail with clear message if absent — indicates no hardware virtualization)
- [x] 3.4 Add task to create symlink `ln -sf /var/lib/k0s/kubelet /var/lib/kubelet` (workaround for kubevirt/kubevirt#5913)
- [x] 3.5 Add `04-kubevirt-prereqs.yaml` import to `ansible/playbooks/01-k0s/all.yaml`

## 4. k0s Config: Switch to Cilium

- [x] 4.1 Update `01-k0s-install.yaml` k0s config — change `network.provider` from `calico` to `custom`, add `kubeProxy.disabled: true`

## 5. Cilium Kubernetes Manifests

- [x] 5.1 Create `manifests/cilium/` with a Kustomization deploying Cilium via Helm (pin chart version)
- [x] 5.2 Set Cilium Helm values:
  - `k8sServiceHost: __HOMELAB_SITE_LAN_ADDRESS_9__`, `k8sServicePort: 6443`
  - `kubeProxyReplacement: true`
  - `egressGateway.enabled: true`
  - `socketLB.hostNamespaceOnly: true` (required for KubeVirt VM cluster service access)
  - `mtu: 1390` (VXLAN 50b + WireGuard 60b overhead; prevents VM large-flow stalls, cilium#38828)
  - do NOT enable `datapathMode: netkit` (breaks VM MAC addressing, cilium#37265)
- [x] 5.3 Create `manifests/apps/app-cilium.yaml` ArgoCD Application at sync-wave `-1`

## 6. KubeVirt Kubernetes Manifests

- [x] 6.1 Create `manifests/kubevirt/` directory
- [x] 6.2 Add KubeVirt operator install (Helm chart or upstream YAML, pin version)
- [x] 6.3 Add `KubeVirt` CR with `spec.configuration.network.defaultNetworkInterface: passt` to set passt as the default binding
- [x] 6.4 Add CDI (Containerized Data Importer) install (Helm chart or upstream YAML, pin version)
- [x] 6.5 Add KubeVirt hostpath-provisioner-operator install and a `HostPathProvisioner` CR pointing to `/storage/services/kubevirt/`
- [x] 6.6 Create `manifests/apps/app-kubevirt.yaml` ArgoCD Application at sync-wave `1`
- [x] 6.7 Add `app-kubevirt.yaml` to `manifests/app-of-apps.yaml`

## 7. VPN Egress Policy Manifests

- [x] 7.1 Create `manifests/vpn-egress/` directory
- [x] 7.2 Create a `CiliumEgressGatewayPolicy` manifest: selector `egress: vpn`, `egressIP` set to wg0 Address from step 2.6, `excludedCIDRs: [10.244.0.0/16, 10.96.0.0/12, __HOMELAB_SITE_LAN_ADDRESS_1__/24]`
- [x] 7.3 Create a node label patch applying `vpn-gateway: "true"` to the __HOMELAB_SITE_SITE_HOST_3__ node (required by egress gateway node selector)
- [x] 7.4 Create `manifests/apps/app-vpn-egress.yaml` ArgoCD Application at sync-wave `3`
- [x] 7.5 Add `app-vpn-egress.yaml` to `manifests/app-of-apps.yaml`

## 8. Label slskd and qbittorrent

- [x] 8.1 Add `egress: vpn` label to the pod template in `manifests/slskd/deployment.yaml`
- [x] 8.2 Add `egress: vpn` under `podLabels` in `manifests/qbittorrent/values.yaml`

## 9. Cluster Migration

- [ ] 9.1 Verify `/storage/services/` data is intact on __HOMELAB_SITE_SITE_HOST_3__
- [ ] 9.2 Confirm `op whoami` is authenticated on the Ansible control machine (Mac)
- [ ] 9.3 SSH to __HOMELAB_SITE_SITE_HOST_3__ and confirm `/dev/kvm` exists: `ls /dev/kvm`
- [ ] 9.4 On __HOMELAB_SITE_SITE_HOST_3__: `sudo k0s stop && sudo k0s reset`
- [ ] 9.5 Run `01-k0s/01-k0s-install.yaml` (Cilium k0s config)
- [ ] 9.6 Run `01-k0s/03-wireguard.yaml` (provision wg0)
- [ ] 9.7 Run `01-k0s/04-kubevirt-prereqs.yaml` (KVM packages + kubelet symlink)
- [ ] 9.8 Run `02-k8s` playbook to bootstrap ArgoCD
- [ ] 9.9 Wait for wave -1 (Cilium) to reconcile: `cilium status`
- [ ] 9.10 Wait for all remaining ArgoCD waves to reconcile: all apps Running

## 10. Verification

- [ ] 10.1 `ping __HOMELAB_SITE_SITE_HOST_3__.local` resolves correctly from Mac
- [ ] 10.2 `wg show` on __HOMELAB_SITE_SITE_HOST_3__ shows active `wg0` with a connected peer
- [ ] 10.3 Exec into slskd pod: `curl ifconfig.me` returns ProtonVPN server IP
- [ ] 10.4 Exec into a non-VPN pod (e.g., homepage): `curl ifconfig.me` returns home IP
- [ ] 10.5 Confirm Tailscale ingress works: access `slskd.__HOMELAB_SITE_TAILNET_DOMAIN_2__` from Tailscale client
- [ ] 10.6 `kubectl get kubevirt -n kubevirt` shows `Deployed` phase
- [ ] 10.7 Create a test VM with `egress: vpn` label and verify its egress IP is ProtonVPN
- [ ] 10.8 Create a test VM without the label and verify its egress IP is the home IP
- [ ] 10.9 Confirm Prometheus is scraping VPN-labeled pods successfully

## 11. Retire node-level VPN egress (2026-11-26)

The `vpn-pod-egress` capability was never adopted: no pod or VM carried `egress: vpn`. slskd and qbittorrent route through per-pod gluetun sidecars from `manifests/components/gluetun-protonvpn` instead, because each needs its own NAT-PMP forwarded port.

- [x] 11.1 Remove `manifests/vpn-egress/` and `manifests/apps/app-vpn-egress.yaml`
- [x] 11.2 Disable `wg-quick@wg0` on __HOMELAB_SITE_SITE_HOST_3__ via `00-system/07-disable-services.yaml`
- [ ] 11.3 Decide whether to turn off `egressGateway` in the Cilium values (requires a Cilium rollout)
