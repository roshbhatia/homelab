import json, urllib.request, urllib.error, urllib.parse, sys, os, time, calendar, re

SLSKD_BASE = "http://slskd.slskd.svc.cluster.local:5030"
SLSKD_KEY  = os.environ.get("SLSKD_API_KEY", "")
if not SLSKD_KEY:
    print("ERROR: SLSKD_API_KEY not set"); sys.exit(1)

def slskd(method, path, body=None):
    req = urllib.request.Request(
        f"{SLSKD_BASE}{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"X-API-Key": SLSKD_KEY, "Content-Type": "application/json"},
        method=method)
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        raw = resp.read()
        return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return {"_err": e.code}
    except Exception as e:
        print(f"  slskd error {path}: {e}")
        return {}

PURGE_MIN_AGE_MIN = 240

def _age_minutes(stamp, now):
    """Minutes since an slskd RFC3339 stamp, or None if it cannot be read.

    slskd writes a variable number of fractional digits (7 here, fewer
    elsewhere), so pad or trim the fraction to the 6 that %f accepts rather
    than slicing a fixed width. None means "do not touch it".
    """
    if not stamp:
        return None
    m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?", stamp)
    if not m:
        return None
    frac = (m.group(2) or "0")[:6].ljust(6, "0")
    try:
        t = time.strptime(f"{m.group(1)}.{frac}", "%Y-%m-%dT%H:%M:%S.%f")
    except ValueError:
        return None
    return (now - calendar.timegm(t)) / 60.0

def purge_failed_transfers():
    """Clear long-dead transfers so soularr can re-queue those albums.

    This used to sit after the reconnect branch, so it only ran when slskd
    had actually dropped. slskd stays connected, so it effectively never
    ran and 268 dead entries accumulated.
    """
    now = time.time()
    transfers = slskd("GET", "/api/v0/transfers/downloads")
    purged = skipped = 0
    for u in (transfers if isinstance(transfers, list) else []):
        user = urllib.parse.quote(u.get("username", ""), safe="")
        for dr in u.get("directories", []):
            for f in dr.get("files", []):
                if not any(x in f.get("state", "") for x in
                           ("Aborted", "Errored", "TimedOut", "Rejected", "Cancelled")):
                    continue
                age_min = _age_minutes(
                    f.get("endedAt") or f.get("enqueuedAt") or f.get("requestedAt"), now)
                if age_min is None or age_min < PURGE_MIN_AGE_MIN:
                    skipped += 1          # too fresh, or unparseable: leave it to soularr
                    continue
                slskd("DELETE", f"/api/v0/transfers/downloads/{user}/{f['id']}?remove=true")
                purged += 1
    print(f"Purged {purged} dead transfers older than {PURGE_MIN_AGE_MIN}m "
          f"({skipped} left for soularr) — soularr will re-queue on next run.")

app = slskd("GET", "/api/v0/application")
server = app.get("server", {})
state     = server.get("state", "Unknown")
connected = server.get("isConnected", False)
logged_in = server.get("isLoggedIn", False)

print(f"slskd state: {state}  connected={connected}  loggedIn={logged_in}")

if connected and logged_in:
    print("OK — already connected and logged in.")
    purge_failed_transfers()
    sys.exit(0)

purge_failed_transfers()

print("Disconnected. Waiting 90s before reconnect attempt (Soulseek rate-limit backoff)...")
time.sleep(90)

print("Sending reconnect...")
slskd("PUT", "/api/v0/server/connect")
time.sleep(15)

app2     = slskd("GET", "/api/v0/application")
state2   = app2.get("server", {}).get("state", "Unknown")
logged2  = app2.get("server", {}).get("isLoggedIn", False)
print(f"Post-reconnect state: {state2}  loggedIn={logged2}")

if not logged2:
    print("Still not connected after reconnect — will retry next cycle.")
    sys.exit(0)          # already purged above, before the sleeps

print("Reconnected!")
