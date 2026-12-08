import argparse
import base64
import json
from pathlib import Path
import secrets
import subprocess

from publish import OCI_REPOSITORY, REGISTRY_HOST


KUBECTL = ["kubectl", "--namespace", "argocd"]


def kubectl(*args: str, input_text: str | None = None) -> str:
    return subprocess.run(
        [*KUBECTL, *args], input=input_text, check=True, text=True, stdout=subprocess.PIPE
    ).stdout


def apply(document: dict) -> None:
    kubectl(
        "apply", "--server-side", "--field-manager=homelab-site-bootstrap", "-f", "-",
        input_text=json.dumps(document),
    )


def get_password(name: str) -> str:
    result = kubectl("get", "secret", name, "--ignore-not-found", "-o", "json")
    if result:
        return base64.b64decode(json.loads(result)["data"]["password"]).decode()
    return secrets.token_urlsafe(36)


def bcrypt(username: str, password: str) -> str:
    result = subprocess.run(
        ["htpasswd", "-niB", username], input=password + "\n", text=True,
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return result.stdout.strip().split(":", 1)[1]


def secret(name: str, values: dict[str, str], labels: dict[str, str] | None = None) -> None:
    # Use data so server-side apply tracks the actual fields stored by the API.
    apply({
        "apiVersion": "v1", "kind": "Secret",
        "metadata": {"name": name, "namespace": "argocd", "labels": labels or {}},
        "data": {key: base64.b64encode(value.encode()).decode() for key, value in values.items()},
    })


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap the private OCI registry and client trust")
    parser.add_argument("--manifest", type=Path, default=Path("tools/site/secure-registry.yaml"))
    args = parser.parse_args()

    reader = get_password("site-artifacts-source")
    writer = get_password("site-registry-writer")
    secret("site-artifacts-source", {
        "url": "oci://" + OCI_REPOSITORY,
        "type": "oci",
        "name": "homelab-site-artifacts",
        "username": "argocd",
        "password": reader,
    }, {"argocd.argoproj.io/secret-type": "repository"})
    secret("site-registry-writer", {"password": writer})
    secret("site-artifacts-auth", {
        "reader-bcrypt": bcrypt("argocd", reader),
        "writer-bcrypt": bcrypt("renderer", writer),
    })
    kubectl("apply", "--server-side", "--field-manager=homelab-site-bootstrap", "-f", "-",
            input_text=args.manifest.read_text())
    kubectl("rollout", "status", "deployment/site-artifacts", "--timeout=180s")
    ca = kubectl("exec", "deployment/site-artifacts", "-c", "https", "--",
                 "cat", "/data/caddy/pki/authorities/local/root.crt")
    if not ca.startswith("-----BEGIN CERTIFICATE-----"):
        raise RuntimeError("The OCI registry did not generate a CA certificate")
    for name, key in (("argocd-tls-certs-cm", REGISTRY_HOST), ("site-registry-ca", "ca.crt")):
        apply({
            "apiVersion": "v1", "kind": "ConfigMap",
            "metadata": {"name": name, "namespace": "argocd"},
            "data": {key: ca},
        })
    print("Installed the private OCI registry and its CA")


if __name__ == "__main__":
    main()
