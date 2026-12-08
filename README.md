# Homelab

## Make a change

- List the [playbooks](ansible/playbooks/) with `task ansible-up`. Apply one with `task ansible-up -- <playbook>`.
- Edit the application's [manifest directory](manifests/). Argo CD discovers its `gitops/application.yaml` alongside the workload files. Use the [kro service graphs](manifests/kro/) for shared route and network policy patterns. Set only `tailnetHost` on a `ServiceRoute` for tailnet-only access.

Run `task deps:validate` after changing dependency pins.
