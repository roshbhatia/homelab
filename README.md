# Homelab

Ansible configures `__HOMELAB_SITE_SITE_HOST_3__`, the Ubuntu host running k0s. Argo CD deploys workloads from `main`. Most application data lives under `/storage/services`.

Open the service directory on the [home network](https://homepage.__HOMELAB_SITE_SITE_DOMAIN_1__/) or [Tailscale](https://homepage.__HOMELAB_SITE_TAILNET_DOMAIN_2__/). Check deployments in [Argo CD](https://argocd.__HOMELAB_SITE_TAILNET_DOMAIN_2__/).

On the BOOX, add the [OPDS catalog](https://pushread.__HOMELAB_SITE_TAILNET_DOMAIN_2__/api/v1/opds) in PushRead over Tailscale. Download a book and open it in NeoReader.

For reading position, connect KOSync for Boox and Readest’s **KOReader** integration to `https://grimmory.__HOMELAB_SITE_TAILNET_DOMAIN_2__/api/koreader`. Use file-content matching and the `homelab.grimmory-kosync` login in 1Password.

## Make a change

- List the [playbooks](ansible/playbooks/) with `task ansible-up`. Apply one with `task ansible-up -- <playbook>`.
- Edit the [manifests](manifests/) and [per-service ingress and network policy values](manifests/apps/services/). Set `lan: false` on an ingress to keep it tailnet-only.
- See [site configuration](site/) for rendered commands and Tailscale policy updates.

Run `task deps:validate` after changing dependency pins. For cluster recovery, start with the [1Password bootstrap instructions](manifests/1password-connect/README.md).

## Browser access to K9s

Use SSH local forwarding to the node's loopback listener:

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:7682:127.0.0.1:7682 HOST
```

Open http://127.0.0.1:7682/ while the SSH connection is active.

## slskd download quarantine

The daily `slskd-download-quarantine` job checks up to 1,500 completed FLAC
paths per run, resuming from its previous position. It skips files modified in
the last 30 days and checks that the live Lidarr library has a FLAC with the
same audio fingerprint. If slskd has queued or active downloads, the job
skips that run. Each batch is limited to 10 GiB and preserves the original
paths under `/storage/services/slskd/data/.download-quarantine`.

Review quarantined batches before deciding whether to purge them. Quarantined
files still occupy pool space. To restore a file, move it from its batch back
to the corresponding location under the slskd data directory after confirming
that the original path is vacant.
