#!/bin/sh
set -eu

case "$1" in
  *Username*) cat /run/homelab-git/username ;;
  *Password*) cat /run/homelab-git/password ;;
  *) exit 1 ;;
esac
