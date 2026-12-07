import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get(
    "GRIMMORY_BASE_URL",
    "http://grimmory.grimmory.svc.cluster.local:6060",
).rstrip("/")

def request(path, *, method="GET", payload=None, token=None, timeout=300):
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    api_request = urllib.request.Request(
        f"{base_url}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(api_request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        body = error.read().decode(errors="replace")
        raise RuntimeError(
            f"{method} {path} returned HTTP {error.code}: {body}"
        ) from error

    return json.loads(body) if body else None

login = request(
    "/api/v1/auth/login",
    method="POST",
    payload={
        "username": os.environ["GRIMMORY_USERNAME"],
        "password": os.environ["GRIMMORY_PASSWORD"],
    },
)
token = login["accessToken"]

library_name = os.environ.get("GRIMMORY_LIBRARY_NAME", "Ebooks")
library_path = os.environ.get("GRIMMORY_LIBRARY_PATH", "/books")
libraries = request("/api/v1/libraries", token=token)
matching_libraries = [item for item in libraries if item["name"] == library_name]
if len(matching_libraries) != 1:
    raise RuntimeError(
        f"expected one Grimmory library named {library_name!r}, "
        f"found {len(matching_libraries)}"
    )

library = matching_libraries[0]
matching_paths = [item for item in library["paths"] if item["path"] == library_path]
if len(matching_paths) != 1:
    raise RuntimeError(
        f"expected one path {library_path!r} in library {library_name!r}, "
        f"found {len(matching_paths)}"
    )

pending_page = request(
    "/api/v1/bookdrop/files?status=pending&page=0&size=500",
    token=token,
)
pending_files = pending_page["content"]
if not pending_files:
    print("bookdrop pending=0 imported=0 failed=0")
    raise SystemExit(0)

finalize_files = []
for pending_file in pending_files:
    metadata = dict(
        pending_file.get("fetchedMetadata")
        or pending_file.get("originalMetadata")
        or {}
    )
    thumbnail_url = metadata.get("thumbnailUrl")
    if thumbnail_url and "/api/v1/media/bookdrop" in thumbnail_url:
        metadata.pop("thumbnailUrl")
    finalize_files.append(
        {
            "fileId": pending_file["id"],
            "libraryId": library["id"],
            "pathId": matching_paths[0]["id"],
            "metadata": metadata,
        }
    )

result = request(
    "/api/v1/bookdrop/imports/finalize",
    method="POST",
    payload={"selectAll": False, "files": finalize_files},
    token=token,
)
print(
    f"bookdrop pending={len(pending_files)} "
    f"imported={result['successfullyImported']} failed={result['failed']}"
)
for file_result in result["results"]:
    if not file_result["success"]:
        print(
            f"ERROR: {file_result['fileName']}: {file_result['message']}",
            file=os.sys.stderr,
        )
if result["failed"]:
    raise SystemExit(1)
