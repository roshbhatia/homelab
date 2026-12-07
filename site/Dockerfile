FROM ghcr.io/getsops/sops:v3.13.3@sha256:857f5a151ac0b2bfc55c1e4e5581d66fb8e268e4d106b38e74191f3bac9d58ea AS sops
FROM ghcr.io/oras-project/oras:v1.3.5@sha256:2f43a2bd4797df77ab38cf24ec92ae34a98a82cdf4ec507537e44081c603630e AS oras
FROM ghcr.io/astral-sh/uv:0.13.7@sha256:96f40d3904aad8d0bd010539001d36c8e2188b981e1334471a90c4a1d93bb490 AS uv

FROM docker.io/library/python:3.13-alpine@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
RUN apk add --no-cache git
COPY --from=sops /usr/local/bin/sops /usr/local/bin/sops
COPY --from=oras /bin/oras /usr/local/bin/oras
COPY --from=uv /uv /uvx /usr/local/bin/
WORKDIR /opt/homelab-site
COPY pyproject.toml bootstrap_registry.py render.py publish.py ./
ENV UV_CACHE_DIR=/opt/uv-cache UV_TOOL_DIR=/opt/uv-cache/tools UV_NO_MANAGED_PYTHON=1
RUN mkdir /opt/uv-cache && chown 1000:1000 /opt/uv-cache /opt/homelab-site
USER 1000:1000
RUN uvx --from /opt/homelab-site homelab-site-publish --help
ENTRYPOINT ["uvx", "--offline", "--from", "/opt/homelab-site", "homelab-site-publish"]
