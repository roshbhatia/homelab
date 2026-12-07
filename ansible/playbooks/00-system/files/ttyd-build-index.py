"""Build ttyd's index.html with Ioskeley Mono inlined as @font-face.

Managed by ansible/playbooks/00-system/08-ttyd.yaml.

ttyd has no static-file option and no font option: -t only reaches xterm.js,
which resolves fontFamily in the browser. -I is the one hook, and ttyd's index
carries the whole client bundle inlined, so the file has to start as ttyd's own
output. It is compiled into the binary and is not on disk anywhere, so the only
way to read it is over HTTP from a running ttyd.

So: start a throwaway ttyd on loopback with no -I, take its pristine index,
inject the faces, and write the result. Nothing upstream is vendored into git
and a ttyd upgrade regenerates from the new binary rather than going stale.

The faces are base64 data: URIs and not a CDN link. This page is served on the
tailnet and should not need the public internet to render, and a CDN would also
see every load.

argv: <ttyd-binary> <fonts-dir> <output-path>
exit 0 unchanged, 1 rewrote the file. Any other exit is a failure.
"""

import base64
import hashlib
import http.client
import os
import pathlib
import subprocess
import sys
import time

SCRATCH_PORT = 47681

FACES = [
    ("Regular", 400, "normal"),
    ("Bold", 700, "normal"),
    ("Italic", 400, "italic"),
    ("BoldItalic", 700, "italic"),
]

def fetch_pristine_index(ttyd: str) -> str:
    proc = subprocess.Popen(
        [ttyd, "-p", str(SCRATCH_PORT), "-i", "lo", "/bin/true"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 15
        last = None
        while time.monotonic() < deadline:
            try:
                conn = http.client.HTTPConnection("127.0.0.1", SCRATCH_PORT, timeout=5)
                conn.request("GET", "/")
                response = conn.getresponse()
                if response.status == 200:
                    return response.read().decode("utf-8")
                last = f"HTTP {response.status}"
            except OSError as err:
                last = str(err)
            time.sleep(0.25)
        raise SystemExit(f"scratch ttyd never answered on {SCRATCH_PORT}: {last}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

def build_style(fonts_dir: pathlib.Path) -> tuple[str, str]:
    blocks = []
    digest = hashlib.sha256()
    for stem, weight, style in FACES:
        raw = (fonts_dir / f"IoskeleyMono-{stem}.woff2").read_bytes()
        digest.update(raw)
        encoded = base64.b64encode(raw).decode("ascii")
        blocks.append(
            "@font-face{font-family:'Ioskeley Mono';"
            f"font-weight:{weight};font-style:{style};"
            "font-display:block;"
            f"src:url(data:font/woff2;base64,{encoded}) format('woff2');}}"
        )
    return "".join(blocks), digest.hexdigest()

def main() -> int:
    ttyd, fonts_dir, output = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])

    version = subprocess.run(
        [ttyd, "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    style, fonts_digest = build_style(fonts_dir)
    stamp = hashlib.sha256(f"{version}|{fonts_digest}".encode()).hexdigest()[:16]
    marker = f"<!--ttyd-index-stamp:{stamp}-->"

    if output.exists() and marker in output.read_text(encoding="utf-8", errors="ignore"):
        return 0

    index = fetch_pristine_index(ttyd)
    if "</head>" not in index:
        raise SystemExit("ttyd index has no </head>; refusing to guess where to inject")

    refit = (
        "<script>document.fonts.ready.then(function(){"
        "window.dispatchEvent(new Event('resize'));});</script>"
    )
    index = index.replace("</head>", f"<style>{style}</style>{refit}{marker}</head>", 1)

    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(output.suffix + ".ansible-tmp")
    tmp.write_text(index, encoding="utf-8")
    os.chmod(tmp, 0o644)
    os.replace(tmp, output)
    return 1

if __name__ == "__main__":
    sys.exit(main())
