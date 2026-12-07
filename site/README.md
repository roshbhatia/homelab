# Site configuration

SOPS stores the site values in `values.enc.json`. The age identity lives in the Homelab vault. The site renderer reads `main`, restores the site values, and publishes the manifests and charts to the registry in the `argocd` namespace. Argo CD still renders the charts and manages resource sync and pruning.

Run work that uses site values through the renderer. Set `SOPS_AGE_KEY_FILE` to the age identity file and use `nix shell nixpkgs#sops -c python3 -B site/run.py <command>`. The command runs in a temporary rendered checkout. `task ansible-up` renders automatically when invoking a playbook.

The cluster bootstrap uses `registry.yaml`, `age-item.yaml`, and `renderer.yaml`. Build the renderer image from this directory and import `localhost/homelab-site-renderer:1` into k0s containerd before applying `renderer.yaml`. The job reads `site-render-age` and `github-credentials` in the `argocd` namespace. For a cold bootstrap, create `site-render-age` with the `keys.txt` field from the Homelab vault before the 1Password operator comes up. Publish the first artifact before applying `manifests/app-of-apps.yaml`.

The Tailscale policy has a separate age identity. The existing Tailscale workflow decrypts and applies `tailscale/acl.enc.json` using its policy-only key.

## Cluster recovery

Keep the encrypted k0s backup and the matching Secret encryption configuration
off the node. The k0s archive includes etcd, certificates, and the controller
configuration. Sanoid maintains local ZFS snapshots for application files.
Recover application volumes from a separate application-data copy after a
pool loss. [k0s backup coverage](https://docs.k0sproject.io/stable/backup/)

On a replacement controller, restore the matching encryption configuration to
`/etc/k0s/secret-encryption.yaml`, owned by `root:root` with mode `0640`, before
starting k0s with the restored etcd data. The configuration contains the key
used to encrypt Kubernetes Secrets. A new key is appropriate for a new cluster
with an empty datastore. [Kubernetes encryption configuration](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)

Check the hourly local storage monitors with
`systemctl status sanoid-monitor@snapshots.service sanoid-monitor@capacity.service`.
Monitor warnings appear in the node's systemd journal.
