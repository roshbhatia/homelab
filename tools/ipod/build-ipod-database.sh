#!/usr/bin/env bash
set -euo pipefail

DEVICE=/mnt/ipod
SRC=/storage/tmp/rockbox
BUILD=/storage/tmp/rockbox-dbtool
TARGET=ipodvideo
IMAGE=rockbox-dbtool:local
BIN="database.$TARGET"

MODE=${1:-run}
[[ "$MODE" == "--rebuild" ]] && { rm -rf "$BUILD"; MODE=run; }

if [[ ! -d "$SRC" ]]; then
  echo "cloning rockbox source (slow, a few minutes)…"
  git clone --depth 1 https://github.com/Rockbox/rockbox.git "$SRC"
fi

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "building $IMAGE…"
  docker build -t "$IMAGE" - <<'DOCKERFILE'
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential libsdl1.2-dev libsdl2-dev perl && \
    rm -rf /var/lib/apt/lists/*
DOCKERFILE
fi

if [[ ! -x "$BUILD/$BIN" ]]; then
  echo "building database tool for $TARGET…"
  mkdir -p "$BUILD"
  docker run --rm \
    -v "$SRC":/src -v "$BUILD":/build -w /build \
    -u "$(id -u):$(id -g)" \
    "$IMAGE" bash -euc "
      /src/tools/configure --target=$TARGET --type=D
      make -j\$(nproc)
    "
  [[ -x "$BUILD/$BIN" ]] || { echo "build produced no $BIN" >&2; exit 1; }
fi
echo "tool: $BUILD/$BIN"

if [[ "$MODE" == "--selftest" ]]; then
  T=$(mktemp -d)
  mkdir -p "$T/.rockbox" "$T/Music"
  mapfile -t samples < <(find /storage/services/lidarr/music -name '*.mp3' 2>/dev/null | head -5)
  for f in "${samples[@]}"; do cp "$f" "$T/Music/"; done
  docker run --rm -v "$T":/dap -v "$BUILD":/build -w /dap \
    -u "$(id -u):$(id -g)" "$IMAGE" "/build/$BIN"
  echo "--- selftest output ---"
  ls -la "$T/.rockbox/"*.tcd 2>/dev/null || { echo "no .tcd produced" >&2; rm -rf "$T"; exit 1; }
  rm -rf "$T"
  echo "selftest OK"
  exit 0
fi

if [[ ! -d "$DEVICE/.rockbox" ]]; then
  echo "no $DEVICE/.rockbox — is the iPod mounted?" >&2
  exit 1
fi

OLD=$(mktemp -d)
if compgen -G "$DEVICE/.rockbox/*.tcd" >/dev/null; then
  echo "stashing existing .tcd files"
  mv "$DEVICE"/.rockbox/*.tcd "$OLD"/
fi

echo "indexing $DEVICE (reads tags for every track)…"
if docker run --rm -v "$DEVICE":/dap -v "$BUILD":/build -w /dap \
     -u "$(id -u):$(id -g)" "$IMAGE" "/build/$BIN"; then
  n=$(ls "$DEVICE"/.rockbox/*.tcd 2>/dev/null | wc -l)
  if [[ "$n" -gt 0 ]]; then
    echo "wrote $n .tcd files"
    rm -rf "$OLD"
  else
    echo "tool exited 0 but wrote nothing — restoring previous database" >&2
    mv "$OLD"/*.tcd "$DEVICE/.rockbox/" 2>/dev/null || true
    exit 1
  fi
else
  echo "indexer failed — restoring previous database" >&2
  mv "$OLD"/*.tcd "$DEVICE/.rockbox/" 2>/dev/null || true
  exit 1
fi

sync
echo
echo "done. On the iPod: Main Menu > Database. Do NOT run Initialize Now —"
echo "that discards this and rescans on-device for hours."
