## ADDED Requirements

### Requirement: KubeVirt operator installed and operational
KubeVirt SHALL be installed on the k0s cluster such that `VirtualMachine` and `VirtualMachineInstance` resources can be created and managed via standard Kubernetes tooling (`kubectl`, ArgoCD).

#### Scenario: VM can be defined and started
- **WHEN** a `VirtualMachine` manifest is applied to the cluster
- **THEN** KubeVirt creates a virt-launcher pod, boots the VM, and the VMI reaches `Running` phase

#### Scenario: KubeVirt survives cluster recreation
- **WHEN** the cluster is recreated and ArgoCD reconciles
- **THEN** the KubeVirt operator and CRDs are reinstalled automatically at sync-wave 1 without manual intervention

### Requirement: VMs use passt network binding
All VMs SHALL use the `passt` network binding mode for their primary interface.

#### Scenario: VM traffic is visible to Cilium
- **WHEN** a VM with passt binding sends outbound traffic
- **THEN** the traffic exits through the virt-launcher pod's `eth0` interface, and Cilium's BPF programs apply to it as they would for a regular pod

#### Scenario: VM can reach cluster services
- **WHEN** a VM makes a connection to a Kubernetes ClusterIP service
- **THEN** the connection succeeds (requires Cilium `socketLB.hostNamespaceOnly: true`)

### Requirement: VMs opt-in to VPN egress via label
VMs SHALL be able to opt-in to ProtonVPN egress using the same `egress: vpn` label mechanism as pods, by setting the label in `spec.template.metadata.labels` of the `VirtualMachine` resource.

#### Scenario: Labeled VM egress exits via ProtonVPN
- **WHEN** a `VirtualMachine` has label `egress: vpn` in its template metadata
- **THEN** the virt-launcher pod carries that label, the `CiliumEgressGatewayPolicy` selects it, and the VM's internet-bound traffic exits via wg0

#### Scenario: Unlabeled VM egress is unaffected
- **WHEN** a `VirtualMachine` does not have the `egress: vpn` label
- **THEN** its traffic exits via the host's default route, not through wg0

### Requirement: Dynamic PVC provisioning for VM disks
A StorageClass with dynamic provisioning SHALL be available for VM disk PVCs, backed by local node storage at `/storage/services/kubevirt/`.

#### Scenario: DataVolume import creates a bound PVC
- **WHEN** a `DataVolume` referencing a cloud image URL is created
- **THEN** CDI imports the image into a PVC that is bound and ready for the VM to consume

#### Scenario: VM disk persists across VM restarts
- **WHEN** a VM is stopped and restarted
- **THEN** the VM disk PVC is unchanged and the VM boots from the same disk state

### Requirement: KubeVirt host prerequisites provisioned via Ansible
The __HOMELAB_SITE_SITE_HOST_3__ host SHALL have KVM packages installed and the kubelet path symlink created before KubeVirt is deployed.

#### Scenario: KVM is available on the node
- **WHEN** KubeVirt virt-handler starts on the node
- **THEN** `/dev/kvm` is present and KubeVirt does not fall back to software emulation

#### Scenario: kubelet symlink resolves KubeVirt path assumptions
- **WHEN** KubeVirt virt-handler accesses pod volume mounts
- **THEN** it finds them at `/var/lib/kubelet/` via the symlink to `/var/lib/k0s/kubelet/`
