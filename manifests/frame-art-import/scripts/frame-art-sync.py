import fcntl
import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DOCENT_URL = "http://docent.docent.svc.cluster.local:8000"
IMPORT_DIR = Path("/imports")
STATE_FILE = Path("/state/frame-art-sync.json")
SYNC_SOURCE = "copyparty.frame-art-import"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
MIN_FILE_AGE_SECONDS = 120

def request_json(url, method="GET", payload=None, timeout=60):
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
        return json.loads(body) if body else {}

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as image:
        for chunk in iter(lambda: image.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def save_state(state):
    fd, temporary = tempfile.mkstemp(prefix=".frame-art-sync.", dir=STATE_FILE.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(state, output, indent=2, sort_keys=True)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def upload(path, relative_path):
    boundary = "----frame-art-sync-" + os.urandom(12).hex()
    content_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    title = path.stem.replace("\r", " ").replace("\n", " ")
    filename = path.name.replace('"', "_").replace("\r", "_").replace("\n", "_")
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="matte"\r\n\r\n'
        "shadowbox_polar\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="filename"\r\n\r\n'
        f"{title}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8") + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("ascii")
    request = urllib.request.Request(
        f"{DOCENT_URL}/api/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read())
    if not result.get("content_id"):
        raise RuntimeError(f"Docent returned no content id for {relative_path}")
    return result["content_id"]

def set_sync_metadata(content_id, relative_path, digest):
    sync_record = {
        "source": SYNC_SOURCE,
        "filename": relative_path,
        "sha256": digest,
    }
    request_json(
        f"{DOCENT_URL}/api/artwork-meta/{urllib.parse.quote(content_id, safe='')}",
        method="PUT",
        payload={"frame_sync": sync_record},
    )
    return sync_record

def main():
    os.umask(0o077)
    lock_path = STATE_FILE.with_suffix(".lock")
    with lock_path.open("w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = {"artwork": {}}
        if STATE_FILE.exists():
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(state, dict) or not isinstance(state.get("artwork"), dict):
                raise ValueError(f"Invalid sync state: {STATE_FILE}")

        local_records = state["artwork"]
        files = sorted(
            path for path in IMPORT_DIR.rglob("*")
            if path.is_file() and path.suffix.lower() in ALLOWED_EXTENSIONS
            and not any(part.startswith(".") for part in path.relative_to(IMPORT_DIR).parts)
        )
        settled_files = []
        has_changed_files = False
        failed = 0
        for path in files:
            relative_path = path.relative_to(IMPORT_DIR).as_posix()
            try:
                if time.time() - path.stat().st_mtime < MIN_FILE_AGE_SECONDS:
                    print(f"Waiting for upload to settle: {relative_path}")
                    continue
                if path.stat().st_size > MAX_UPLOAD_BYTES:
                    raise ValueError(f"File exceeds Docent's 50 MiB upload limit: {relative_path}")
                digest = sha256(path)
                settled_files.append((path, relative_path, digest))
                local = local_records.get(relative_path, {})
                if local.get("sha256") != digest:
                    has_changed_files = True
            except (OSError, ValueError) as error:
                failed += 1
                print(f"Failed {relative_path}: {error}", file=sys.stderr)

        live_ids = set()
        metadata = {}
        if has_changed_files:
            inventory = request_json(f"{DOCENT_URL}/api/art/refresh", method="POST")
            if inventory.get("stale"):
                raise RuntimeError("Docent returned a stale Frame inventory; refusing to sync")
            live_ids = {
                item["content_id"] for item in inventory.get("items", [])
                if isinstance(item, dict) and isinstance(item.get("content_id"), str)
            }
            metadata = request_json(f"{DOCENT_URL}/api/artwork-meta").get("artwork", {})

        uploaded = skipped = 0

        for path, relative_path, digest in settled_files:
            try:
                stat = path.stat()
                if stat.st_size > MAX_UPLOAD_BYTES:
                    raise ValueError(f"File exceeds Docent's 50 MiB upload limit: {relative_path}")
                local = local_records.get(relative_path, {})
                if local.get("sha256") == digest and not has_changed_files:
                    skipped += 1
                    continue
                if local.get("sha256") == digest and local.get("content_id") in live_ids:
                    content_id = local["content_id"]
                    record = metadata.get(content_id, {})
                    sync_record = record.get("frame_sync", {}) if isinstance(record, dict) else {}
                    if not isinstance(sync_record, dict) or sync_record.get("sha256") != digest:
                        metadata[content_id] = {"frame_sync": set_sync_metadata(content_id, relative_path, digest)}
                    skipped += 1
                    continue

                known_id = None
                for content_id, record in metadata.items():
                    sync_record = record.get("frame_sync", {}) if isinstance(record, dict) else {}
                    if not isinstance(sync_record, dict):
                        continue
                    if (
                        content_id in live_ids
                        and sync_record.get("source") == SYNC_SOURCE
                        and sync_record.get("filename") == relative_path
                        and sync_record.get("sha256") == digest
                    ):
                        known_id = content_id
                        break
                if known_id:
                    local_records[relative_path] = {"sha256": digest, "content_id": known_id}
                    skipped += 1
                    continue

                content_id = upload(path, relative_path)
                local_records[relative_path] = {"sha256": digest, "content_id": content_id}
                live_ids.add(content_id)
                save_state(state)
                metadata[content_id] = {"frame_sync": set_sync_metadata(content_id, relative_path, digest)}
                print(f"Uploaded {relative_path}: {content_id}")
                uploaded += 1
            except (OSError, urllib.error.URLError, ValueError, RuntimeError) as error:
                failed += 1
                print(f"Failed {relative_path}: {error}", file=sys.stderr)

        print(f"Frame art sync: {uploaded} uploaded, {skipped} unchanged, {failed} failed")
        if failed:
            return 1
        return 0

try:
    raise SystemExit(main())
except (OSError, urllib.error.URLError, ValueError, RuntimeError) as error:
    print(f"Frame art sync stopped: {error}", file=sys.stderr)
    raise SystemExit(1)
