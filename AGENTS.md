# Homelab repository guidance

- Keep runnable projects and utilities under `tools/`. [Media ingest](tools/media-ingest/) contains the K8s job image and builds through [its GitHub Actions workflow](.github/workflows/media-ingest-ci.yml).
- Keep workloads, routes, storage claims, and references to secrets in the owning `manifests/<app>/` directory. Argo CD discovers service applications from `gitops/application.yaml` inside each manifest directory.
- Use the kro `ServiceRoute` and `ServiceAccessPolicy` kinds for repeated routing and access patterns. Keep workloads, storage, secrets, and bespoke routes as native Kubernetes resources.
- Use Kubernetes resources for workload scheduling and configuration. Manage host packages, the k0s controller and workers, and the NFS server in [sysinit](https://github.com/roshbhatia/sysinit/tree/main/hosts).
- Use SOPS site markers for private infrastructure values and 1Password item references for application credentials. Keep plaintext credentials and hydrated site bundles outside Git. Run the site publisher with `uvx --from ./tools/site homelab-site-publish`.
- Keep downloader and library data on the same filesystem for hard links. Use retained PVCs for app state and verify a restore before moving data.
- Run `task deps:validate` after changing dependency pins. Render and validate affected manifests before deployment.
- Keep repository Markdown in root `README.md` and `AGENTS.md`.
- Regenerate `README.md` with `task readme` after adding or removing a service directory. GitHub Actions also regenerates it on `main`.

## Site configuration

SOPS stores the site values in `tools/site/values.enc.json`. The age identity lives in the Homelab vault. The site renderer reads GitHub `main` and publishes the restored manifests to the private OCI registry. The renderer tags each artifact with its Git revision and promotes it to `main` after upload. Argo CD generates and reconciles applications from the registry.

Run work that uses site values through the renderer. Set `SOPS_AGE_KEY_FILE` to the age identity file and use `nix shell nixpkgs#sops -c python3 -B tools/site/run.py <command>`. The command runs in a temporary rendered checkout.

For a fresh controller, install the Vorgossos NixOS configuration, reconnect the existing storage pool, and run `task recover:network` from this repository. This installs the rendered addresses in `/etc/homelab/network.env`. Install the Secret encryption configuration before starting k0s. Verify that `findmnt /storage/services` reports the expected ZFS dataset. For a deliberately empty cluster only, create `/etc/k0s/initialize-empty` before the first start and remove it after k0s creates its CA. Start `homelab-network`, `nfs-server` and `k0scontroller` on the controller. For an etcd restore, follow the recovery section below before starting the controller.

For routine access, use the `homelab` kubectl context. [sysinit](https://github.com/roshbhatia/sysinit/blob/main/features/kubernetes/kubectl.nix) seeds it in `~/.kube/homelab.yaml` on personal hosts. It connects through the [Tailscale operator's API server proxy](https://tailscale.com/docs/kubernetes-operator/api-server-access), which authenticates by tailnet identity and stores no cluster credential. `manifests/tailscale-rbac/` owns the access bindings. The proxy runs in the cluster, so keep the administrator kubeconfig for bootstrap and recovery.

Use a dedicated administrator kubeconfig for bootstrap. On the operator machine, set `umask 077`, run `ssh __HOMELAB_SITE_SITE_LOGIN_1__@__HOMELAB_SITE_SITE_HOST_3__ 'sudo -n k0s kubeconfig admin' > homelab.kubeconfig` outside the checkout, and change the local API endpoint in that file to `https://__HOMELAB_SITE_LAN_ADDRESS_9__:6443`. Export its absolute path as `KUBECONFIG`. For the browser terminal on the controller, install the same kubeconfig as `~/.kube/config` for the terminal user with mode 0600. Its `~/.kube/argocd-core.conf` overlay selects the same cluster and user in the `argocd` namespace.

For a new empty datastore, run `task recover:cluster -- --context "$(kubectl config current-context)"` with Helm, kubectl, uv, htpasswd, sops and the personal 1Password CLI session available. This installs Gateway API CRDs, Cilium, Argo CD and the ZFS path provisioner. It restores the Connect, OCI, image-pull and renderer credentials, waits for the first publication and then installs the root Application. Restoring an existing datastore preserves those resources. Inspect Argo CD and the bound volumes before reconciling.

Run `task recover:router` to compare ASUS DHCP DNS and address bounds over SSH. Use `task recover:router -- --apply` to commit a change and restart dnsmasq. With SSH disabled, open the ASUS administration page on the LAN, select **LAN > DHCP Server**, and enter the three values printed by the task. The DHCP range excludes the Cilium service addresses. For optional network console recovery the original receiver was `__HOMELAB_SITE_LAN_ADDRESS_3__:6666`.

Run the publisher outside the cluster with `uvx --from ./tools/site homelab-site-publish --ca CA_FILE --password-file WRITER_PASSWORD_FILE` from a machine that can reach the registry. To roll back, suspend the renderer CronJob, then run the publisher with `--promote-digest sha256:…` and reconcile Argo CD. Resume the CronJob when ready to deploy the current Git revision.

The Tailscale policy has a separate age identity. The existing Tailscale workflow decrypts and applies `tailscale/acl.enc.json` using its policy-only key.

## Cluster recovery

Keep the encrypted k0s backup and the matching Secret encryption configuration
off the node. The k0s archive includes etcd, certificates, and the controller
configuration. The host retains the Sanoid snapshot policy. Its timer was inactive at cutover. Starting `sanoid.timer` resumes both snapshots and retention pruning.
Recover application volumes from a separate application-data copy after a
pool loss. [k0s backup coverage](https://docs.k0sproject.io/stable/backup/)

Finances, Audiobookshelf, and Lidarr bind their existing ZFS state
directories through retained local persistent volumes. Restore the files to
their original directories before deploying the workloads on a replacement
node. Keep SQLite database writers on Vorgossos. Worker-eligible applications
tolerate the compute taint and mount shared files over NFSv4. Grimmory and RomM
use the existing directories on Vorgossos. Restore their directory ownership
(UID/GID 1000) on the NFS server before starting the frontends. Keep the
retained grimmory-data claim for recovery. Recover Grimmory's database from a logical MariaDB dump. Keep the shared
media directories on the same filesystem so imports can preserve hard links.

On a replacement controller, restore the matching encryption configuration to
`/etc/k0s/secret-encryption.yaml`, owned by `root:root` with mode `0640`, before
starting k0s with the restored etcd data. On the replacement host, keep the controller stopped, run `sudo k0s restore /path/to/k0s_backup.tar.gz` against the empty k0s data directory, then start `k0scontroller`. The configuration contains the key
used to encrypt Kubernetes Secrets. A new key is appropriate for a new cluster
with an empty datastore. [Kubernetes encryption configuration](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)

The K9s portal uses a dedicated Tailscale identity in `/var/lib/tailscaled-k9s`. Restore that state or enroll the replacement with `sudo tailscale --socket=/run/tailscaled-k9s/tailscaled.sock up --hostname=k9s`. Set its HTTPS target with `sudo tailscale --socket=/run/tailscaled-k9s/tailscaled.sock serve --bg --https=443 http://127.0.0.1:7682` and verify access from the tailnet.
