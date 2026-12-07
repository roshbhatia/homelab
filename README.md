# Homelab

## Make a change

- List the [playbooks](ansible/playbooks/) with `task ansible-up`. Apply one with `task ansible-up -- <playbook>`.
- Edit the [manifests](manifests/) and [per-service ingress and network policy values](manifests/apps/services/). Set `lan: false` on an ingress to keep it tailnet-only.
- See [site configuration](site/) for rendered commands and Tailscale policy updates.

Run `task deps:validate` after changing dependency pins. For cluster recovery, start with the [1Password bootstrap instructions](manifests/1password-connect/README.md).
