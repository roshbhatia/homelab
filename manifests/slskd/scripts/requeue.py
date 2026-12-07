import json, urllib.request, urllib.error, urllib.parse, sys, os
from datetime import datetime, timezone, timedelta

SLSKD_BASE = "http://slskd.slskd.svc.cluster.local:5030"
LIDARR_BASE = "http://lidarr.lidarr.svc.cluster.local:8686"
STALE_QUEUE_MINUTES = 60

SLSKD_KEY = os.environ.get("SLSKD_API_KEY", "")
if not SLSKD_KEY:
    print("ERROR: SLSKD_API_KEY env var not set")
    sys.exit(1)

LIDARR_KEY = os.environ.get("LIDARR_API_KEY", "")
if not LIDARR_KEY:
    print("ERROR: LIDARR_API_KEY env var not set")
    sys.exit(1)

def slskd_req(method, path, body=None):
    req = urllib.request.Request(
        f"{SLSKD_BASE}{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"X-API-Key": SLSKD_KEY, "Content-Type": "application/json"},
        method=method)
    try:
        return json.loads(urllib.request.urlopen(req).read() or b"{}")
    except urllib.error.HTTPError:
        return {}

def lidarr_req(method, path, body=None):
    req = urllib.request.Request(
        f"{LIDARR_BASE}{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"X-Api-Key": LIDARR_KEY, "Content-Type": "application/json"},
        method=method)
    try:
        return json.loads(urllib.request.urlopen(req).read() or b"{}")
    except urllib.error.HTTPError:
        return {}

now = datetime.now(timezone.utc)

transfers = slskd_req("GET", "/api/v0/transfers/downloads")
bad = []
stale_queued = []
for u in transfers:
    for dr in u.get("directories", []):
        for f in dr.get("files", []):
            state = f.get("state", "")
            if "Aborted" in state or "Errored" in state or "TimedOut" in state or "Cancelled" in state:
                bad.append({"id": f["id"], "username": u["username"],
                            "filename": f["filename"]})
            elif state == "Queued, Remotely":
                enqueued_str = f.get("enqueuedAt", "") or f.get("requestedAt", "")
                if enqueued_str:
                    try:
                        enqueued_dt = datetime.fromisoformat(enqueued_str)
                        if enqueued_dt.tzinfo is None:
                            enqueued_dt = enqueued_dt.replace(tzinfo=timezone.utc)
                        age = now - enqueued_dt
                        if age > timedelta(minutes=STALE_QUEUE_MINUTES):
                            stale_queued.append({
                                "id": f["id"], "username": u["username"],
                                "filename": f["filename"],
                                "age_min": int(age.total_seconds() // 60),
                            })
                    except Exception:
                        pass

deleted = 0

for t in bad:
    user_enc = urllib.parse.quote(t["username"], safe="")
    slskd_req("DELETE", f"/api/v0/transfers/downloads/{user_enc}/{t['id']}?remove=true")
    short = t["filename"].split("\\")[-1][-55:]
    print(f"  Dropped errored [{t['username']}]: {short}")
    deleted += 1

if stale_queued:
    print(f"Found {len(stale_queued)} stale remotely-queued transfers (>{STALE_QUEUE_MINUTES}min)")
for t in stale_queued:
    user_enc = urllib.parse.quote(t["username"], safe="")
    slskd_req("DELETE", f"/api/v0/transfers/downloads/{user_enc}/{t['id']}?remove=true")
    short = t["filename"].split("\\")[-1][-50:]
    print(f"  Cancelled stale [{t['age_min']}min, {t['username']}]: {short}")
    deleted += 1

if not bad and not stale_queued:
    print("No aborted/errored/stale transfers.")

queue = lidarr_req("GET", "/api/v1/queue?pageSize=200&includeUnknownArtistItems=true")
removed = 0
for item in queue.get("records", []):
    state = item.get("trackedDownloadState", "")
    status = item.get("status", "")

    if state == "importFailed":
        added_str = item.get("added", "")
        try:
            added_dt = datetime.fromisoformat(added_str.replace("Z", "+00:00"))
            age = now - added_dt
            if age > timedelta(minutes=15):
                lidarr_req("DELETE",
                    f"/api/v1/queue/{item['id']}?removeFromClient=false&blocklist=false&skipRedownload=false")
                proto = item.get("protocol", "")
                print(f"  Cleared importFailed [{proto}, {int(age.total_seconds()//60)}min]: {item['title'][:50]}")
                removed += 1
                continue
        except Exception:
            pass

    if state == "importPending":
        out = item.get("outputPath", "")
        proto = item.get("protocol", "")
        should_clear = False
        reason = ""
        stuck_threshold = timedelta(minutes=120) if "Torrent" in proto else timedelta(minutes=15)
        if out and not os.path.isdir(out):
            should_clear = True
            reason = "output dir missing"
        elif out and os.path.isdir(out):
            audio_exts = {".mp3", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".wma"}
            try:
                all_files = []
                for root, _, fnames in os.walk(out):
                    for f in fnames:
                        if os.path.splitext(f)[1].lower() in audio_exts:
                            all_files.append(f)
            except Exception:
                all_files = []
            untagged = [f for f in all_files
                        if any(tok in f.lower() for tok in ["untitled", "[untitled]", "unknown"])]
            if all_files and len(untagged) == len(all_files):
                should_clear = True
                reason = f"all {len(all_files)} files untagged"
                import shutil
                try:
                    shutil.rmtree(out)
                    reason += " (deleted from disk)"
                except Exception as e:
                    reason += f" (disk delete failed: {e})"
            elif not all_files:
                should_clear = True
                reason = "no audio files found"
            else:
                added_str = item.get("added", "")
                try:
                    added_dt = datetime.fromisoformat(added_str.replace("Z", "+00:00"))
                    age = now - added_dt
                    if age > stuck_threshold:
                        should_clear = True
                        reason = f"stuck {int(age.total_seconds()//60)}min"
                except Exception:
                    pass
        if should_clear:
            lidarr_req("DELETE",
                f"/api/v1/queue/{item['id']}?removeFromClient=false&blocklist=false&skipRedownload=false")
            print(f"  Cleared stuck import [{proto}, {reason}]: {item['title'][:50]}")
            removed += 1
            continue

    if status == "downloadClientUnavailable" and state != "importPending":
        added_str = item.get("added", "")
        try:
            added_dt = datetime.fromisoformat(added_str.replace("Z", "+00:00"))
            age = now - added_dt
            if age > timedelta(minutes=30):
                proto = item.get("protocol", "")
                lidarr_req("DELETE",
                    f"/api/v1/queue/{item['id']}?removeFromClient=false&blocklist=false&skipRedownload=false")
                print(f"  Cleared unavailable client [{proto}, {int(age.total_seconds()//60)}min]: {item['title'][:50]}")
                removed += 1
                continue
        except Exception:
            pass

    if item.get("protocol") != "SoulseekDownloadProtocol":
        continue

    if status in ("warning", "failed", "completed") and state != "importPending":
        lidarr_req("DELETE",
            f"/api/v1/queue/{item['id']}?removeFromClient=false&blocklist=false&skipRedownload=false")
        print(f"  Re-queued in Lidarr: {item['title'][:60]}")
        removed += 1
        continue

    if status == "queued" and stale_queued:
        added_str = item.get("added", "")
        try:
            added_dt = datetime.fromisoformat(added_str.replace("Z", "+00:00"))
            age = now - added_dt
            if age > timedelta(minutes=STALE_QUEUE_MINUTES):
                lidarr_req("DELETE",
                    f"/api/v1/queue/{item['id']}?removeFromClient=false&blocklist=false&skipRedownload=false")
                print(f"  Re-queued stale Lidarr item [{int(age.total_seconds()//60)}min]: {item['title'][:55]}")
                removed += 1
                continue
        except Exception:
            pass

print(f"Done — dropped {deleted} from slskd, triggered {removed} Lidarr re-searches via new peers")
