import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


SITE_MARKER = re.compile(rb"__HOMELAB_SITE_[A-Z_]+_[0-9]+__")


def render_site(source: Path, values_file: Path, output: Path) -> None:
    source = source.resolve()
    output = output.resolve()
    if not source.is_dir() or output.exists() or source in output.parents:
        raise ValueError("Use a new output directory outside the source tree")

    values_file = values_file.resolve()
    values_path = values_file.relative_to(source) if values_file.is_relative_to(source) else None
    decrypted = subprocess.check_output(["sops", "decrypt", str(values_file)])
    values = json.loads(decrypted)
    if not isinstance(values, dict) or any(
        not SITE_MARKER.fullmatch(key.encode()) or not isinstance(value, str) or not value
        for key, value in values.items()
    ):
        raise ValueError("Malformed site values")

    replacements = {key.encode(): value.encode() for key, value in values.items()}
    used_markers = set()
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".homelab-site-") as temporary:
        rendered = Path(temporary) / "tree"
        shutil.copytree(source, rendered, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        rendered.chmod(0o700)
        for path in rendered.rglob("*"):
            if not path.is_file() or path.is_symlink() or path.relative_to(rendered) == values_path:
                continue
            content = path.read_bytes()
            markers = set(SITE_MARKER.findall(content))
            if not markers:
                continue
            if not markers <= replacements.keys():
                raise ValueError(f"Unknown site marker in {path.relative_to(rendered)}")
            used_markers.update(markers)
            path.write_bytes(SITE_MARKER.sub(lambda match: replacements[match[0]], content))

        if used_markers != replacements.keys():
            raise ValueError("Site values include unused markers")
        rendered.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render a private homelab checkout")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--values", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    render_site(args.source, args.values or args.source / "tools" / "site" / "values.enc.json", args.output)
