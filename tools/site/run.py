import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from render import render_site


parser = argparse.ArgumentParser(description="Run a command from a private rendered homelab checkout")
parser.add_argument("command", nargs=argparse.REMAINDER)
arguments = parser.parse_args()
if not arguments.command:
    parser.error("provide a command to run")

source = Path(__file__).resolve().parents[2]
os.umask(0o077)
with tempfile.TemporaryDirectory(prefix="homelab-site-") as temporary:
    rendered = Path(temporary) / "rendered"
    render_site(source, source / "tools" / "site" / "values.enc.json", rendered)
    raise SystemExit(subprocess.call(arguments.command, cwd=rendered, env=os.environ | {"HOMELAB_SITE_RENDERED": "1"}))
