# Homelab repository guidance

- Keep application source under `apps/<app>/` with its own build and runtime entry points. [Media ingest](apps/media-ingest/) contains the K8s job image and builds through [its GitHub Actions workflow](.github/workflows/media-ingest-ci.yml).
- Keep workloads, routes, storage claims, and references to secrets in the owning `manifests/<app>/` directory. Argo CD discovers service applications from `gitops/application.yaml` inside each manifest directory.
- Use the kro `ServiceRoute` and `ServiceAccessPolicy` kinds for repeated routing and access patterns. Keep workloads, storage, secrets, and bespoke routes as native Kubernetes resources.
- Use Kubernetes resources for workload scheduling and configuration. Use [Ansible](ansible/playbooks/) for host packages, storage setup, and cluster bootstrap.
- Use SOPS site markers for private infrastructure values and 1Password item references for application credentials. Keep plaintext credentials and hydrated site bundles outside Git. Run the site publisher with `uvx --from ./site homelab-site-publish`.
- Keep downloader and library data on the same filesystem for hard links. Use retained PVCs for app state and verify a restore before moving data.
- Run `task deps:validate` after changing dependency pins. Render and validate affected manifests before deployment.
- Keep repository Markdown in root `README.md` and `AGENTS.md`.
