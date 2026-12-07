import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

from render import render_site


GIT_URL = "https://github.com/roshbhatia/homelab.git"
OCI_REPOSITORY = "site-registry.argocd.svc.cluster.local:5000/manifests"
OCI_REFERENCE = f"{OCI_REPOSITORY}:main"
REVISION_ANNOTATION = "org.opencontainers.image.revision"


def prepare_manifests(rendered: Path, archive: Path) -> None:
    apps = rendered / "manifests" / "apps"
    for path in [rendered / "manifests" / "app-of-apps.yaml", *apps.glob("*.yaml")]:
        original = path.read_text()
        converted = original.replace(GIT_URL, f"oci://{OCI_REPOSITORY}")
        if path.name == "applicationset-services.yaml":
            generator = "    - git:\n"
            if converted.count(generator) != 1:
                raise ValueError("The services ApplicationSet must have one Git generator")
            converted = converted.replace(generator, "    - oci:\n")
        if converted != original:
            path.write_text(converted)

    with tarfile.open(archive, "w:gz") as package:
        for directory in ("manifests", "charts"):
            package.add(rendered / directory, arcname=directory)


def publish() -> None:
    revision = os.environ.get("HOMELAB_SOURCE_BRANCH", "main")
    with tempfile.TemporaryDirectory(prefix="homelab-site-") as temp:
        directory = Path(temp)
        source = directory / "source"
        subprocess.run(
            ["git", "clone", "--quiet", "--depth", "1", "--branch", revision, GIT_URL, str(source)],
            check=True,
        )
        commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
        existing = subprocess.run(
            ["oras", "manifest", "fetch", "--plain-http", OCI_REFERENCE], capture_output=True
        )
        if (
            existing.returncode == 0
            and json.loads(existing.stdout).get("annotations", {}).get(REVISION_ANNOTATION) == commit
        ):
            print(f"Already published {commit}")
            return

        rendered = directory / "rendered"
        archive = directory / "site-manifests.tgz"
        render_site(source, source / "site" / "values.enc.json", rendered)
        prepare_manifests(rendered, archive)
        subprocess.run(
            [
                "oras", "push", "--plain-http", "--annotation", f"{REVISION_ANNOTATION}={commit}",
                OCI_REFERENCE, f"{archive.name}:application/vnd.oci.image.layer.v1.tar+gzip",
            ],
            cwd=directory,
            check=True,
        )
        print(f"Published {commit}")


if __name__ == "__main__":
    os.umask(0o077)
    publish()
