FROM rust:1.96.0-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config libssl-dev libfontconfig1-dev libdbus-1-dev dpkg-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /source
ENV CARGO_TARGET_DIR=/build/target
ENV CARGO_HOME=/build/cargo

# Source, build cache, and package output are mounted by the build command.
CMD ["cargo", "build", "--locked", "--release", "--jobs", "4", "-p", "wezterm", "-p", "wezterm-mux-server"]
