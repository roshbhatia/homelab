"""Quarantine old slskd downloads with a verified current library counterpart."""

import argparse
import bisect
import csv
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
from urllib.request import Request, urlopen

DAY = 86400
HOST_DATA = Path("/storage/services/slskd/data")
HOST_LIBRARY = Path("/storage/services/lidarr/music")
PARTIAL_EXTENSIONS = {".flac", ".mp3", ".m4a", ".ogg", ".opus", ".wav", ".ape", ".wma", ".aac"}


def regular(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    return info if stat.S_ISREG(info.st_mode) else None


def local_path(value, host_root, root):
    path = Path(value)
    if not path.is_relative_to(host_root):
        raise ValueError(f"Unexpected path in review: {path}")
    relative = path.relative_to(host_root)
    local = root / relative
    if ".." in relative.parts or local.resolve() != local:
        raise ValueError(f"Unsafe path in review: {path}")
    return local


def files(root, excluded=()):
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [name for name in dirs if name not in excluded and not name.startswith(".")]
        for name in names:
            yield Path(directory) / name


def flac_fingerprint(path):
    with path.open("rb", buffering=0) as source:
        header = source.read(42)
    if (
        len(header) == 42
        and header[:4] == b"fLaC"
        and header[4:8] == b"\x00\x00\x00\x22"
        and any(header[26:42])
    ):
        return header[18:42]
    return None


def same_content(source, target, evidence):
    if evidence == "same FLAC audio fingerprint":
        fingerprint = flac_fingerprint(source)
        return fingerprint is not None and fingerprint == flac_fingerprint(target)
    if source.stat().st_size != target.stat().st_size:
        return False
    with source.open("rb") as a, target.open("rb") as b:
        return hashlib.file_digest(a, "sha256").digest() == hashlib.file_digest(b, "sha256").digest()


def transfers_idle(url, key):
    request = Request(url + "/api/v0/transfers/downloads", headers={"X-API-Key": key})
    with urlopen(request, timeout=15) as response:
        users = json.load(response)
    if not isinstance(users, list):
        raise ValueError("Unexpected slskd downloads response")
    return all(
        transfer["state"].split(",")[0].strip() == "Completed"
        for user in users
        for directory in user["directories"]
        for transfer in directory["files"]
    )


def reviewed(data, library, cutoff):
    seen = set()
    for row in csv.DictReader(sys.stdin):
        group = row["review_group"]
        if group not in {"slskd aged partial", "slskd duplicate audio"}:
            continue
        source = local_path(row["path"], HOST_DATA, data)
        is_partial = group == "slskd aged partial"
        source_root = data / ("incomplete" if is_partial else "downloads")
        if not source.is_relative_to(source_root):
            raise ValueError(f"Unexpected download path: {source}")
        if source.relative_to(source_root).parts[:1] in {("ebooks",), ("audiobooks",)}:
            continue
        if source in seen:
            continue
        seen.add(source)
        evidence = row["evidence"]
        target = None
        if is_partial:
            if source.suffix.lower() not in PARTIAL_EXTENSIONS:
                continue
        else:
            if evidence not in {"same FLAC audio fingerprint", "byte-identical"}:
                raise ValueError(f"Unexpected comparison: {evidence}")
            target = local_path(row["current_library_path"], HOST_LIBRARY, library)
            if any(part.startswith(".") for part in target.relative_to(library).parts):
                raise ValueError(f"Library counterpart is in quarantine: {target}")
        yield source, target, evidence, cutoff - (90 if is_partial else 7) * DAY


def scheduled(data, library, cursor, cutoff, scan_limit):
    paths = sorted(
        str(path.relative_to(data))
        for path in files(data / "downloads", ("ebooks", "audiobooks"))
        if path.suffix.lower() == ".flac"
    )
    start = bisect.bisect_right(paths, cursor)
    window = paths[start:start + scan_limit]
    if not window:
        return [], "", 0
    by_fingerprint = {}
    for path in files(library):
        if path.suffix.lower() != ".flac" or not regular(path):
            continue
        fingerprint = flac_fingerprint(path)
        if fingerprint:
            by_fingerprint.setdefault(fingerprint, path)
    candidates = []
    for relative in window:
        source = data / relative
        info = regular(source)
        if info and info.st_nlink == 1 and info.st_mtime <= cutoff:
            target = by_fingerprint.get(flac_fingerprint(source))
            if target:
                candidates.append((source, target, "same FLAC audio fingerprint", cutoff))
    next_cursor = window[-1] if start + len(window) < len(paths) else ""
    return candidates, next_cursor, len(window)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink


def plan(candidates, max_bytes):
    results = []
    allocated = 0
    for source, target, evidence, cutoff in candidates:
        info = regular(source)
        if not info or info.st_nlink != 1 or info.st_mtime > cutoff:
            continue
        blocks = info.st_blocks * 512
        if allocated + blocks > max_bytes:
            break
        other = regular(target) if target is not None else None
        if target is not None and (other is None or not same_content(source, target, evidence)):
            continue
        results.append((source, target, evidence, info, other))
        allocated += blocks
    return results


def quarantine_files(results, data, quarantine, transfers_are_idle):
    if not results or not transfers_are_idle():
        return 0, 0
    batch = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%dT%H%M%SZ-", time.gmtime()), dir=quarantine))
    moved = allocated = 0
    for source, target, evidence, info, other in results:
        current = regular(source)
        counterpart = regular(target) if target is not None else None
        if current is None or identity(current) != identity(info):
            continue
        if other is not None and (counterpart is None or identity(counterpart) != identity(other)):
            continue
        relative = source.relative_to(data)
        destination = batch / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        source.rename(destination)
        print(json.dumps({"path": str(relative), "quarantine": str(destination), "evidence": evidence}), flush=True)
        moved += 1
        allocated += info.st_blocks * 512
    return moved, allocated


def execute(args, data, library, quarantine, transfers_are_idle):
    if not transfers_are_idle():
        print("Skipped: slskd has a download in progress or queued")
        return
    cursor_path = quarantine / ".cursor"
    now = time.time()
    if args.review:
        candidates = reviewed(data, library, now)
        next_cursor = None
        scanned = None
    else:
        cursor = cursor_path.read_text().strip() if cursor_path.exists() else ""
        candidates, next_cursor, scanned = scheduled(data, library, cursor, now - 30 * DAY, args.scan_limit)
    results = plan(candidates, args.max_gib * 1024**3)
    moved = allocated = 0
    if args.apply:
        moved, allocated = quarantine_files(results, data, quarantine, transfers_are_idle)
        if next_cursor is not None and moved == len(results):
            staged = cursor_path.with_suffix(".tmp")
            staged.write_text(next_cursor + "\n")
            staged.replace(cursor_path)
    print(json.dumps({"mode": "quarantine" if args.apply else "review", "scanned": scanned,
                      "eligible": len(results), "eligible_allocated_bytes": sum(row[3].st_blocks * 512 for row in results),
                      "moved": moved, "quarantined_allocated_bytes": allocated}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("/app"))
    parser.add_argument("--library", type=Path, default=Path("/music"))
    parser.add_argument("--url", default="http://slskd.slskd.svc.cluster.local:5030")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--review", action="store_true", help="Revalidate audit CSV from stdin")
    parser.add_argument("--scan-limit", type=int, default=1500)
    parser.add_argument("--max-gib", type=int, default=10)
    args = parser.parse_args()
    if args.scan_limit < 1 or args.max_gib < 1:
        parser.error("scan limit and size limit must be positive")
    data = args.data.resolve(strict=True)
    library = args.library.resolve(strict=True)
    key = os.environ["SLSKD_API_KEY"]
    quarantine = data / ".download-quarantine"
    if quarantine.is_symlink():
        raise ValueError("Quarantine cannot be a symlink")
    def idle():
        return transfers_idle(args.url, key)
    if args.apply:
        quarantine.mkdir(mode=0o700, exist_ok=True)
        with (quarantine / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute(args, data, library, quarantine, idle)
    else:
        execute(args, data, library, quarantine, idle)


if __name__ == "__main__":
    main()
