# Homelab repository guidance

- Keep runnable projects and utilities under `tools/`. [Media ingest](tools/media-ingest/) contains the K8s job image and builds through [its GitHub Actions workflow](.github/workflows/media-ingest-ci.yml).
- Keep workloads, routes, storage claims, and references to secrets in the owning `manifests/<app>/` directory. Argo CD discovers service applications from `gitops/application.yaml` inside each manifest directory.
- Use the kro `ServiceRoute` and `ServiceAccessPolicy` kinds for repeated routing and access patterns. Keep workloads, storage, secrets, and bespoke routes as native Kubernetes resources.
- Use Kubernetes resources for workload scheduling and configuration. Use [Ansible](ansible/playbooks/) for host packages, storage setup, and cluster bootstrap.
- Use SOPS site markers for private infrastructure values and 1Password item references for application credentials. Keep plaintext credentials and hydrated site bundles outside Git. Run the site publisher with `uvx --from ./tools/site homelab-site-publish`.
- Keep downloader and library data on the same filesystem for hard links. Use retained PVCs for app state and verify a restore before moving data.
- Run `task deps:validate` after changing dependency pins. Render and validate affected manifests before deployment.
- Keep repository Markdown in root `README.md` and `AGENTS.md`.
- Regenerate `README.md` with `task readme` after adding or removing a service directory. GitHub Actions also regenerates it on `main`.

## Site configuration

SOPS stores the site values in `tools/site/values.enc.json`. The age identity lives in the Homelab vault. The site renderer reads GitHub `main` and publishes the restored manifests to the private OCI registry. The renderer tags each artifact with its Git revision and promotes it to `main` after upload. Argo CD generates and reconciles applications from the registry.

Run work that uses site values through the renderer. Set `SOPS_AGE_KEY_FILE` to the age identity file and use `nix shell nixpkgs#sops -c python3 -B tools/site/run.py <command>`. The command runs in a temporary rendered checkout. `task ansible-up` renders automatically when invoking a playbook.

For a cold bootstrap, install Argo CD and the `zfs-path` provisioner before applying the root Application. Create the `local-path-zfs` namespace and apply `manifests/local-path-zfs/local-path-zfs.yaml` to start the provisioner. From the repository root, run `uvx --from ./tools/site homelab-site-bootstrap-registry` with an administrator kubeconfig. This installs the registry, issues separate read and write credentials, and configures Argo CD to trust its CA.

Create `site-render-age` in the `argocd` namespace with the `keys.txt` field from the Homelab vault before the 1Password operator starts. Apply `tools/site/renderer.yaml`, run the first renderer Job, then apply `manifests/app-of-apps.yaml`. Populate the 1Password Connect credentials and token with the [bootstrap playbook](ansible/playbooks/02-k8s/02-1password-bootstrap.yaml). The pinned GHCR image contains the publisher and its tooling. The job decrypts the site values inside the cluster.

Run the publisher outside the cluster with `uvx --from ./tools/site homelab-site-publish --ca CA_FILE --password-file WRITER_PASSWORD_FILE` from a machine that can reach the registry. To roll back, suspend the renderer CronJob, then run the publisher with `--promote-digest sha256:…` and reconcile Argo CD. Resume the CronJob when ready to deploy the current Git revision.

The Tailscale policy has a separate age identity. The existing Tailscale workflow decrypts and applies `tailscale/acl.enc.json` using its policy-only key.

## Cluster recovery

Keep the encrypted k0s backup and the matching Secret encryption configuration
off the node. The k0s archive includes etcd, certificates, and the controller
configuration. Sanoid maintains local ZFS snapshots for application files.
Recover application volumes from a separate application-data copy after a
pool loss. [k0s backup coverage](https://docs.k0sproject.io/stable/backup/)

Finances, Audiobookshelf, Lidarr, and Grimmory bind their existing ZFS state
directories through retained local persistent volumes. Restore the files to
their original directories before deploying the workloads on a replacement
node. Recover Grimmory's database from a logical MariaDB dump. Keep the shared
media directories on the same filesystem so imports can preserve hard links.

On a replacement controller, restore the matching encryption configuration to
`/etc/k0s/secret-encryption.yaml`, owned by `root:root` with mode `0640`, before
starting k0s with the restored etcd data. The configuration contains the key
used to encrypt Kubernetes Secrets. A new key is appropriate for a new cluster
with an empty datastore. [Kubernetes encryption configuration](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)

Check the hourly local storage monitors with
`systemctl status sanoid-monitor@snapshots.service sanoid-monitor@capacity.service`.
Monitor warnings appear in the node's systemd journal.
