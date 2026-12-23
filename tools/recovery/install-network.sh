#!/usr/bin/env bash
set -euo pipefail
test "${HOMELAB_SITE_RENDERED:-}" = 1
ssh __HOMELAB_SITE_SITE_LOGIN_1__@__HOMELAB_SITE_SITE_HOST_3__ 'sudo -n install -D -m 0644 /dev/stdin /etc/homelab/network.env' < tools/recovery/network.env
