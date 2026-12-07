#!/usr/bin/env bash

export PATH="/etc/profiles/per-user/__HOMELAB_SITE_SITE_LOGIN_1__/bin:/nix/var/nix/profiles/default/bin:/run/current-system/sw/bin:/usr/bin:/bin"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec python3 "$SCRIPT_DIR/apple-music-to-lidarr.py" \
  --rate-limit 0.5 \
  2>&1
