# Homelab

## Make a change

- List the [playbooks](ansible/playbooks/) with `task ansible-up`. Apply one with `task ansible-up -- <playbook>`.
- Edit the [manifests](manifests/) and the service's route configuration. Homepage keeps its [application declaration, routes, and policy](manifests/homepage/) together. Services using the [shared ingress chart](manifests/apps/services/) set `lan: false` for tailnet-only access.
- See [site configuration](site/) for rendered commands and Tailscale policy updates.

Run `task deps:validate` after changing dependency pins. For cluster recovery, start with the [1Password bootstrap instructions](manifests/1password-connect/README.md).
