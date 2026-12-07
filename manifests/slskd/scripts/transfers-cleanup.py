import json, urllib.request, urllib.error, os, sys
from datetime import datetime, timezone, timedelta

BASE = "http://slskd.slskd.svc.cluster.local:5030"
KEY = os.environ.get("SLSKD_API_KEY", "")
if not KEY:
    print("ERROR: SLSKD_API_KEY not set"); sys.exit(1)

KEEP_DAYS = 7

def req(method, path):
    r = urllib.request.Request(BASE + path,
                               headers={"X-API-Key": KEY}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.read()
    except urllib.error.HTTPError:
        return None
    except Exception as e:
        print(f"  error {path}: {e}"); return None

now = datetime.now(timezone.utc)
cutoff = now - timedelta(days=KEEP_DAYS)
data = json.loads(req("GET", "/api/v0/transfers/downloads") or b"[]")

def parse(ts):
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None

total = 0
to_delete = []
for user in data:
    uname = user.get("username")
    for d in user.get("directories", []):
        for f in d.get("files", []):
            total += 1
            state = f.get("state", "")
            if "Completed" not in state:
                continue
            dt = parse(f.get("endedAt"))
            if dt is None or dt < cutoff:
                to_delete.append((uname, f.get("id")))

print(f"total={total} deleting={len(to_delete)} "
      f"(completed & older than {KEEP_DAYS}d)")
n = 0
for uname, fid in to_delete:
    if uname and fid:
        req("DELETE", f"/api/v0/transfers/downloads/{uname}/{fid}")
        n += 1
print(f"deleted {n}, remaining ~{total - n}")
