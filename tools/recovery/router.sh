#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
  "") mode=check ;;
  --apply) mode=apply ;;
  *) echo "Usage: router.sh [--apply]" >&2; exit 2 ;;
esac
test "${HOMELAB_SITE_RENDERED:-}" = 1
echo 'ASUS LAN > DHCP Server'
echo 'DNS Server 1: __HOMELAB_SITE_LAN_ADDRESS_7__'
echo 'IP Pool Starting Address: __HOMELAB_SITE_LAN_ADDRESS_4__'
echo 'IP Pool Ending Address: __HOMELAB_SITE_LAN_ADDRESS_5__'
ssh -o ConnectTimeout=8 admin@__HOMELAB_SITE_LAN_ADDRESS_2__ sh -s -- "$mode" <<'ROUTER'
set -eu
mode=$1
changed=0
setting() {
  current=$(nvram get "$1")
  printf '%s current=%s desired=%s\n' "$1" "$current" "$2"
  if [ "$mode" = apply ] && [ "$current" != "$2" ]; then
    nvram set "$1=$2"
    changed=1
  fi
}
setting dhcp_dns1_x __HOMELAB_SITE_LAN_ADDRESS_7__
setting dhcp_start __HOMELAB_SITE_LAN_ADDRESS_4__
setting dhcp_end __HOMELAB_SITE_LAN_ADDRESS_5__
if [ "$changed" = 1 ]; then
  nvram commit
  service restart_dnsmasq
fi
ROUTER
