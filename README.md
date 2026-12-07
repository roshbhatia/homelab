# Homelab

## Make a change

- List the [playbooks](ansible/playbooks/) with `task ansible-up`. Apply one with `task ansible-up -- <playbook>`.
- Edit the application's [manifest directory](manifests/). Argo CD discovers its `gitops/application.yaml` alongside the workload files. Services using the [shared ingress chart](charts/service-ingress/) set `lan: false` for tailnet-only access.
- See [site configuration](site/) for rendered commands and Tailscale policy updates.

Run `task deps:validate` after changing dependency pins. For cluster recovery, start with the [1Password bootstrap instructions](manifests/1password-connect/README.md).
