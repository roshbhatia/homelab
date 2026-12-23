# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""Seed an empty k0s cluster from a site-rendered checkout."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import yaml


def run(*command, data=None, capture=False):
    result = subprocess.run(command, input=data, text=True, check=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout


def kube(*args, **kwargs):
    return run("kubectl", *args, **kwargs)


def apply(obj):
    kube("apply", "--server-side", "--field-manager=homelab-bootstrap", "-f", "-",
         data=json.dumps(obj))


def namespace(name):
    apply({"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": name}})


def secret(ns, name, values, kind="Opaque"):
    apply({"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name, "namespace": ns},
           "type": kind, "data": {k: base64.b64encode(v.encode()).decode() for k, v in values.items()}})


def op(item):
    return run("op", "read", "--account", "my.1password.com", "op://Homelab/" + item,
               capture=True).rstrip("\n")


def source(name):
    path = Path(f"manifests/apps/app-{name}.yaml")
    return yaml.safe_load(path.read_text())["spec"]["source"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True, help="Expected current administrator context")
    args = parser.parse_args()
    if os.environ.get("HOMELAB_SITE_RENDERED") != "1":
        parser.error("run through tools/site/run.py")
    if kube("config", "current-context", capture=True).strip() != args.context:
        parser.error("the current kubeconfig context differs from --context")
    gateway = source("gateway-api-crds")
    kube("apply", "--server-side", "-f",
         "https://github.com/kubernetes-sigs/gateway-api/releases/download/"
         + gateway["targetRevision"] + "/standard-install.yaml")
    cilium = source("cilium")
    run("helm", "upgrade", "--install", "cilium", cilium["chart"], "--repo", cilium["repoURL"],
        "--version", cilium["targetRevision"], "-n", "kube-system", "-f", "-", "--wait",
        data=json.dumps(cilium["helm"]["valuesObject"]))
    argo_chart_version = "10.20.12"
    run("helm", "upgrade", "--install", "argocd", "argo-cd", "--repo",
        "https://argoproj.github.io/argo-helm", "--version",
        argo_chart_version,
        "--namespace", "argocd", "--create-namespace", "--wait",
        "--values", "manifests/bootstrap/argocd-values.yaml")

    namespace("1password")
    secret("1password", "op-credentials", {"1password-credentials.json":
           op("homelab.op.credentials-file/1password-credentials.json")})
    secret("1password", "onepassword-token", {"token": op("homelab.op.access-token/credential")})
    secret("argocd", "site-render-age", {"keys.txt": op("homelab.site-rendering/keys.txt")})
    password_hash = run("htpasswd", "-niB", "admin", data=op("homelab.argocd/password") + "\n",
                        capture=True).strip().split(":", 1)[1]
    kube("-n", "argocd", "patch", "secret", "argocd-secret", "--type=merge", "--patch-file=/dev/stdin",
         data=json.dumps({"stringData": {"admin.password": password_hash}}))
    auth = op("homelab.github.pat/username") + ":" + op("homelab.github.pat/password")
    registry = {"auths": {"ghcr.io": {"auth": base64.b64encode(auth.encode()).decode()}}}
    for ns in ("finances", "media-ingest"):
        namespace(ns)
        secret(ns, "ghcr-pull-secret", {".dockerconfigjson": json.dumps(registry)},
               "kubernetes.io/dockerconfigjson")

    namespace("local-path-zfs")
    kube("apply", "-f", "manifests/local-path-zfs/local-path-zfs.yaml")
    run(sys.executable, "-B", "tools/site/bootstrap_registry.py")
    kube("apply", "-f", "tools/site/renderer.yaml")
    job = f"site-render-bootstrap-{int(time.time())}"
    kube("-n", "argocd", "create", "job", job, "--from=cronjob/site-renderer")
    kube("-n", "argocd", "wait", "--for=condition=complete", "job/" + job, "--timeout=10m")
    kube("apply", "-f", "manifests/app-of-apps.yaml")


if __name__ == "__main__":
    main()
