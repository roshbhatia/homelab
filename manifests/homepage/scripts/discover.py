"""Serve the cluster's published services, grouped for the Glance page."""

import http.client
import json
import os
import re
import ssl
import urllib.request
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOKEN_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")
CATALOG = Path("/etc/discovery/catalog.json")
DNS_LABEL = re.compile(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?")


def items(path):
    req = urllib.request.Request(
        "https://kubernetes.default.svc.cluster.local" + path,
        headers={
            "Authorization": "Bearer " + (TOKEN_DIR / "token").read_text().strip()
        },
    )
    tls = ssl.create_default_context(cafile=str(TOKEN_DIR / "ca.crt"))
    with urllib.request.urlopen(req, context=tls, timeout=4) as response:
        return json.load(response)["items"]


def directory():
    catalog = json.loads(CATALOG.read_text())
    domain, lan = os.environ["TS_DOMAIN"], os.environ["LAN_DOMAIN"]
    services, locations = {}, defaultdict(set)
    for obj in items("/apis/discovery.k8s.io/v1/endpointslices"):
        meta = obj["metadata"]
        key = (meta["namespace"], meta["labels"].get("kubernetes.io/service-name"))
        locations[key].update(
            ep["nodeName"] for ep in obj.get("endpoints") or [] if ep.get("nodeName")
        )

    def add(name, route, url, hosts):
        if name == "homepage" or not DNS_LABEL.fullmatch(name):
            return
        row = services.setdefault(name, {"hosts": set(), "tailnet": "", "lan": ""})
        row[route] = url + catalog["landingPaths"].get(name, "")
        row["hosts"].update(hosts)

    for obj in items("/apis/networking.k8s.io/v1/ingresses"):
        spec, ns = obj["spec"], obj["metadata"]["namespace"]
        if spec.get("ingressClassName") != "tailscale":
            continue
        for rule in spec.get("rules", []):
            raw = rule.get("host", "")
            host = raw if "." in raw else raw + "." + domain
            if not host.endswith("." + domain):
                continue
            nodes = set()
            for path in rule.get("http", {}).get("paths", []):
                nodes |= locations[ns, path["backend"].get("service", {}).get("name")]
            add(host.removesuffix("." + domain), "tailnet", "https://" + host, nodes)
    for obj in items("/apis/gateway.networking.k8s.io/v1/httproutes"):
        spec, ns = obj["spec"], obj["metadata"]["namespace"]
        nodes = set()
        for rule in spec.get("rules", []):
            for ref in rule.get("backendRefs", []):
                if ref.get("kind", "Service") == "Service":
                    nodes |= locations[ref.get("namespace", ns), ref["name"]]
        for host in spec.get("hostnames", []):
            if host.endswith("." + lan):
                add(host.removesuffix("." + lan), "lan", "https://" + host, nodes)
    for extra in catalog["extraServices"]:
        name = extra["name"]
        add(name, "tailnet", f"https://{name}.{domain}", [extra["host"]])

    known = {name for entries in catalog["groups"].values() for name in entries}
    other = {name: (name, "") for name in services if name not in known}
    groups = []
    for title, entries in [*catalog["groups"].items(), ("Other", other)]:
        rows = [
            {
                "name": label,
                "note": note,
                "url": services[name]["tailnet"] or services[name]["lan"],
                "lan": services[name]["lan"] if services[name]["tailnet"] else "",
                "hosts": ", ".join(sorted(services[name]["hosts"])),
            }
            for name, (label, note) in entries.items()
            if name in services
        ]
        if rows:
            groups.append({"title": title, "services": rows})
    return {"groups": groups}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            status, body = 200, directory()
        except (OSError, http.client.HTTPException, ValueError, KeyError) as error:
            print(f"Discovery failed: {error}", flush=True)
            status, body = 503, {"error": "discovery failed"}
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8081), Handler).serve_forever()
