#!/usr/bin/env bash
set -euo pipefail

version=2.4.1
release="https://github.com/anomalyco/opencode/releases/download/v$version"
target="$HOME/.local/lib/opencode/$version"
if [[ ! -x "$target/opencode" ]]; then
  mkdir -p "$target"
  scratch=$(mktemp -d "$target/install.XXXXXX")
  trap 'rm -rf "$scratch"' EXIT
  curl -fsSL --retry 3 "$release/opencode-linux-x64.tar.gz" -o "$scratch/release.tar.gz"
  (cd "$scratch" && echo '9ddd18e3faf64eaeccf6a0fcbc96a5c7a14520ae5fd5b61e5be51d894f478b47  release.tar.gz' | sha256sum -c -)
  tar -xzf "$scratch/release.tar.gz" -C "$scratch"
  install -m 0755 "$scratch/opencode" "$target/opencode"
  rm -rf "$scratch"
  trap - EXIT
fi
mkdir -p "$HOME/.local/bin"
ln -sf "$target/opencode" "$HOME/.local/bin/opencode"
export OPENCODE_PASSWORD
OPENCODE_PASSWORD=$(cat "$CREDENTIALS_DIRECTORY/web-password")
exec "$target/opencode" serve --hostname 0.0.0.0 --port 4096
