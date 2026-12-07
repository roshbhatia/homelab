FROM ghcr.io/getsops/sops:v3.13.3@sha256:857f5a151ac0b2bfc55c1e4e5581d66fb8e268e4d106b38e74191f3bac9d58ea AS sops
FROM ghcr.io/oras-project/oras:v1.3.5@sha256:2f43a2bd4797df77ab38cf24ec92ae34a98a82cdf4ec507537e44081c603630e AS oras

FROM docker.io/library/python:3.13-alpine@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
RUN apk add --no-cache git
COPY --from=sops /usr/local/bin/sops /usr/local/bin/sops
COPY --from=oras /bin/oras /usr/local/bin/oras
WORKDIR /opt/homelab-site
COPY render.py publish.py ./
COPY --chmod=755 git-askpass.sh ./
USER 1000:1000
ENTRYPOINT ["python3", "/opt/homelab-site/publish.py"]
