"""Publish a fresh directory after each complete observation of the cluster."""

import concurrent.futures
import http.client
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

TOKEN_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")
CATALOG = Path("/etc/discovery/catalog.json")
OUTPUT = Path("/data/services.json")
DNS_LABEL = re.compile(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?")
CLUSTER_TLS = None


def api(path):
    req = urllib.request.Request(
        "https://kubernetes.default.svc.cluster.local" + path,
        headers={
            "Authorization": "Bearer " + (TOKEN_DIR / "token").read_text().strip()
        },
    )
    with urllib.request.urlopen(req, context=CLUSTER_TLS, timeout=8) as response:
        return json.load(response)


def items(path):
    return api(path)["items"]


def storage_problems():
    """Disk problems that the storage host reports into a ConfigMap."""
    stopped = ["Storage checks have stopped reporting"]
    try:
        data = api("/api/v1/namespaces/homepage/configmaps/host-health")["data"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return stopped
        raise
    if time.time() - int(data["checkedAt"]) > 1200:
        return stopped
    return [
        problem["message"]
        for problem in json.loads(data["problems"])
        if problem["key"].startswith(("disk:", "pool:", "smart:"))
    ]


def http_check(url, path):
    parts = urlsplit(url)
    started = time.monotonic()
    conn = (
        http.client.HTTPSConnection
        if parts.scheme == "https"
        else http.client.HTTPConnection
    )(parts.hostname, parts.port, timeout=4)
    try:
        conn.request(
            "GET", path, headers={"User-Agent": "homelab-homepage/1", "Accept": "*/*"}
        )
        code = conn.getresponse().status
        state = (
            "online"
            if 200 <= code < 300
            else "redirect"
            if 300 <= code < 400
            else "auth"
            if code == 401
            else "issue"
        )
        return {
            "state": state,
            "detail": f"HTTP {code} · {path}",
            "ms": round((time.monotonic() - started) * 1000),
        }
    except (OSError, http.client.HTTPException) as error:
        return {"state": "issue", "detail": str(error)[:160]}
    finally:
        conn.close()


def snapshot():
    catalog = json.loads(CATALOG.read_text())
    domain, lan = os.environ["TS_DOMAIN"], os.environ["LAN_DOMAIN"]
    services, locations = {}, defaultdict(set)
    labels = {
        name: (label, note, group)
        for group, entries in catalog["groups"].items()
        for name, (label, note) in entries.items()
    }
    for obj in items("/apis/discovery.k8s.io/v1/endpointslices"):
        meta = obj["metadata"]
        key = (meta["namespace"], meta["labels"].get("kubernetes.io/service-name"))
        locations[key].update(
            ep["nodeName"]
            for ep in obj.get("endpoints", [])
            if ep.get("nodeName") and ep.get("conditions", {}).get("ready") is not False
        )

    def add(name, route, url, hosts=()):
        if name == "homepage" or not DNS_LABEL.fullmatch(name):
            return
        label, note, group = labels.get(name, (name, "", "Other"))
        row = services.setdefault(
            name,
            {
                "id": name,
                "name": label,
                "note": note,
                "group": group,
                "hosts": set(),
                "routes": {},
            },
        )
        row["routes"][route] = url + catalog["landingPaths"].get(name, "")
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
                nodes.update(
                    locations[ns, path["backend"].get("service", {}).get("name")]
                )
            add(host.removesuffix("." + domain), "Tailnet", "https://" + host, nodes)
    for obj in items("/apis/gateway.networking.k8s.io/v1/httproutes"):
        spec, ns = obj["spec"], obj["metadata"]["namespace"]
        nodes = set()
        for rule in spec.get("rules", []):
            for ref in rule.get("backendRefs", []):
                if ref.get("kind", "Service") == "Service" and ref.get("weight", 1):
                    nodes.update(locations[ref.get("namespace", ns), ref["name"]])
        for host in spec.get("hostnames", []):
            if host.endswith("." + lan):
                add(host.removesuffix("." + lan), "LAN", "https://" + host, nodes)
    for obj in items("/api/v1/services?labelSelector=homelab.io%2Fexpose%3Dtrue"):
        meta, ports = obj["metadata"], obj["spec"].get("ports", [])
        if ports:
            name, ns = meta["name"], meta["namespace"]
            add(
                name,
                "Cluster",
                f"http://{name}.{ns}.svc.cluster.local:{ports[0]['port']}",
                locations[ns, name],
            )
    for extra in catalog["extraServices"]:
        name = extra["name"]
        add(
            name,
            "Tailnet",
            extra.get("url", f"https://{name}.{domain}"),
            [extra["host"]],
        )

    hosts = []
    for node in items("/api/v1/nodes"):
        ready = next(
            (c for c in node["status"]["conditions"] if c["type"] == "Ready"), {}
        )
        control = "node-role.kubernetes.io/control-plane" in node["metadata"]["labels"]
        hosts.append(
            {
                "name": node["metadata"]["name"],
                "role": "Control plane" if control else "Worker",
                "state": {"True": "online", "False": "issue"}.get(
                    ready.get("status"), "unknown"
                ),
                "detail": "Kubernetes · " + ready.get("reason", "Unknown"),
            }
        )
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        checks = []
        for entry in services.values():
            entry["hosts"] = sorted(entry["hosts"])
            route = next(
                key for key in ("Tailnet", "LAN", "Cluster") if key in entry["routes"]
            )
            entry["checkedRoute"] = route
            checks.append(
                (
                    entry,
                    pool.submit(
                        http_check,
                        entry["routes"][route],
                        catalog["checks"].get(entry["id"], "/"),
                    ),
                )
            )
        for entry, future in checks:
            entry.update(future.result())
    return {
        "services": sorted(services.values(), key=lambda x: x["name"].casefold()),
        "hosts": sorted(hosts, key=lambda x: x["name"]),
        "front": catalog["front"],
        "groups": [*catalog["groups"], "Other"],
        "problems": storage_problems(),
        "generatedAt": datetime.now(UTC).isoformat(),
    }


if __name__ == "__main__":
    CLUSTER_TLS = ssl.create_default_context(cafile=str(TOKEN_DIR / "ca.crt"))
    while True:
        try:
            data = snapshot()
            temporary = OUTPUT.with_suffix(".tmp")
            temporary.write_text(json.dumps(data))
            temporary.replace(OUTPUT)
            print(
                f"Observed {len(data['services'])} services and {len(data['hosts'])} hosts",
                flush=True,
            )
        except (OSError, http.client.HTTPException, ValueError, KeyError) as error:
            print(f"Snapshot failed: {error}", flush=True)
        time.sleep(45)
