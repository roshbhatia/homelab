import json, urllib.request, urllib.error, os, sys
from datetime import datetime, timezone, timedelta

BASE = "http://slskd.slskd.svc.cluster.local:5030"
KEY = os.environ.get("SLSKD_API_KEY", "")
if not KEY:
    print("ERROR: SLSKD_API_KEY not set"); sys.exit(1)

KEEP_MINUTES = 15

def req(method, path):
    r = urllib.request.Request(BASE + path,
                               headers={"X-API-Key": KEY}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        return None
    except Exception as e:
        print(f"  error {path}: {e}"); return None

now = datetime.now(timezone.utc)
data = json.loads(req("GET", "/api/v0/searches") or b"[]")

to_delete = []
for s in data:
    if "Completed" not in s.get("state", ""):
        continue  # leave anything still in progress
    ts = s.get("endedAt") or s.get("startedAt") or ""
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    except Exception:
        dt = None
    if dt is None or (now - dt) > timedelta(minutes=KEEP_MINUTES):
        to_delete.append(s["id"])

print(f"total={len(data)} deleting={len(to_delete)} "
      f"(completed & older than {KEEP_MINUTES}m)")
n = 0
for i in to_delete:
    req("DELETE", "/api/v0/searches/" + i); n += 1
print(f"deleted {n}, remaining ~{len(data) - n}")
