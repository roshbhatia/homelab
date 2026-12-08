import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

from render import render_site


GIT_URL = "https://github.com/roshbhatia/homelab.git"
REGISTRY_HOST = "site-artifacts.argocd.svc.cluster.local"
OCI_REPOSITORY = f"{REGISTRY_HOST}/manifests"
REVISION_ANNOTATION = "org.opencontainers.image.revision"


def manifest(references: list[str], reference: str) -> dict | None:
    result = subprocess.run(
        ["oras", "manifest", "fetch", *references, reference],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return json.loads(result.stdout)
    if "not found" in result.stderr.lower() or "manifest_unknown" in result.stderr.lower():
        return None
    raise RuntimeError("OCI manifest lookup failed")


def archive_site(rendered: Path, archive: Path) -> None:
    def normalize(entry: tarfile.TarInfo) -> tarfile.TarInfo:
        entry.uid = entry.gid = entry.mtime = 0
        entry.uname = entry.gname = ""
        return entry

    with archive.open("wb") as output:
        with gzip.GzipFile(fileobj=output, filename="", mode="wb", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as package:
                package.add(rendered / "manifests", arcname="manifests", filter=normalize)
                charts = rendered / "charts"
                if charts.is_dir():
                    package.add(charts, arcname="charts", filter=normalize)


def publish(oras_flags: list[str], directory: Path) -> None:
    source = directory / "source"
    revision = os.environ.get("HOMELAB_SOURCE_BRANCH", "main")
    subprocess.run(
        ["git", "clone", "--quiet", "--depth", "1", "--branch", revision, GIT_URL, str(source)],
        check=True,
    )
    commit = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    artifact = f"{OCI_REPOSITORY}:git-{commit}"
    existing = manifest(oras_flags, artifact)
    if existing is None:
        rendered = directory / "rendered"
        render_site(source, source / "tools" / "site" / "values.enc.json", rendered)
        archive = directory / "site-manifests.tgz"
        archive_site(rendered, archive)
        created = subprocess.check_output(
            ["git", "-C", str(source), "show", "-s", "--format=%cI"], text=True
        ).strip()
        subprocess.run(
            ["oras", "push", *oras_flags, "--annotation", f"{REVISION_ANNOTATION}={commit}",
             "--annotation", f"org.opencontainers.image.created={created}",
             artifact, f"{archive.name}:application/vnd.oci.image.layer.v1.tar+gzip"],
            cwd=directory,
            check=True,
        )
    elif existing.get("annotations", {}).get(REVISION_ANNOTATION) != commit:
        raise RuntimeError("The existing OCI artifact has the wrong Git revision")

    current = manifest(oras_flags, f"{OCI_REPOSITORY}:main")
    if current and current.get("annotations", {}).get(REVISION_ANNOTATION) == commit:
        print(f"Already promoted {commit}")
        return
    subprocess.run(["oras", "tag", *oras_flags, artifact, "main"], check=True)
    print(f"Promoted {commit}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish the rendered site as a private OCI artifact")
    parser.add_argument("--ca", type=Path, default=Path("/run/site-registry-ca/ca.crt"))
    parser.add_argument("--password-file", type=Path, default=Path("/run/site-registry-writer/password"))
    parser.add_argument("--promote-digest", help="Promote an existing artifact to main")
    args = parser.parse_args()
    if args.promote_digest and not re.fullmatch(r"sha256:[0-9a-f]{64}", args.promote_digest):
        parser.error("Provide a valid sha256 manifest digest")

    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="homelab-site-") as temporary:
        directory = Path(temporary)
        oras_flags = ["--registry-config", str(directory / "credentials.json"), "--ca-file", str(args.ca)]
        with args.password_file.open("rb") as password:
            subprocess.run(
                ["oras", "login", *oras_flags, "--username", "renderer", "--password-stdin", REGISTRY_HOST],
                stdin=password,
                check=True,
            )
        if args.promote_digest:
            artifact = f"{OCI_REPOSITORY}@{args.promote_digest}"
            candidate = manifest(oras_flags, artifact)
            if not candidate or not candidate.get("annotations", {}).get(REVISION_ANNOTATION):
                parser.error("The digest does not identify a published site artifact")
            subprocess.run(["oras", "tag", *oras_flags, artifact, "main"], check=True)
        else:
            publish(oras_flags, directory)


if __name__ == "__main__":
    main()
