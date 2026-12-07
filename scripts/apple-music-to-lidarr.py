"""Import artists from Apple Music and/or Spotify into Lidarr.

Usage:
  python3 scripts/apple-music-to-lidarr.py [--spotify] [--dry-run] [--help]
"""

import argparse
import base64
import difflib
import hashlib
import http.server
import json
import os
import plistlib
import re
import secrets
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from threading import Thread

LIDARR_URL = "https://lidarr.__HOMELAB_SITE_TAILNET_DOMAIN_2__"
LIDARR_ROOT_FOLDER = "/music"
OP_PATH = "op://Homelab/homelab.soularr/lidarr_api_key"
SPOTIFY_REDIRECT = "http://127.0.0.1:8888/callback"
SPOTIFY_SCOPES = "user-library-read playlist-read-private"
DEFAULT_LIBRARY = os.path.expanduser("~/Music/Library.xml")

class DuplicateArtist(Exception):
    """Lidarr already has this artist."""

class LidarrClient:
    def __init__(self, base_url, api_key, dry_run=False):
        self.base = base_url.rstrip("/")
        self.key = api_key
        self.dry_run = dry_run

    def _request(self, method, path, body=None, params=None):
        url = f"{self.base}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = json.dumps(body).encode() if body else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("X-Api-Key", self.key)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                body_text = e.read().decode(errors="replace")[:300]
                if e.code == 401:
                    sys.exit(f"[error] Lidarr returned 401 — check your API key.\n{body_text}")
                if e.code == 422 or (e.code == 400 and "ArtistExistsValidator" in body_text):
                    raise DuplicateArtist(body_text) from e
                if e.code in (429, 503) and attempt == 0:
                    time.sleep(2)
                    continue
                raise RuntimeError(f"HTTP {e.code} {path}: {body_text}") from e

    def _get(self, path, params=None):
        return self._request("GET", path, params=params)

    def _post(self, path, body):
        return self._request("POST", path, body=body)

    def get_quality_profile_id(self, name=None):
        profiles = self._get("/api/v1/qualityprofile")
        if not profiles:
            sys.exit("[error] No quality profiles found in Lidarr.")
        if name:
            match = next((p for p in profiles if p["name"].lower() == name.lower()), None)
            if not match:
                available = ", ".join(p["name"] for p in profiles)
                sys.exit(f"[error] Quality profile '{name}' not found. Available: {available}")
            return match["id"]
        return profiles[0]["id"]

    def get_metadata_profile_id(self, name=None):
        profiles = self._get("/api/v1/metadataprofile")
        if not profiles:
            sys.exit("[error] No metadata profiles found in Lidarr.")
        if name:
            match = next((p for p in profiles if p["name"].lower() == name.lower()), None)
            if not match:
                available = ", ".join(p["name"] for p in profiles)
                sys.exit(f"[error] Metadata profile '{name}' not found. Available: {available}")
            return match["id"]
        return profiles[0]["id"]

    def get_existing_artists(self):
        artists = self._get("/api/v1/artist")
        return {n for n in (_normalise(a["artistName"]) for a in artists) if n}

    def lookup_artist(self, name):
        try:
            return self._get("/api/v1/artist/lookup", params={"term": name})
        except Exception:
            return []

    def add_artist(self, candidate, quality_id, metadata_id, root_folder):
        payload = {
            "foreignArtistId": candidate["foreignArtistId"],
            "artistName": candidate["artistName"],
            "qualityProfileId": quality_id,
            "metadataProfileId": metadata_id,
            "monitored": True,
            "monitor": "all",
            "rootFolderPath": root_folder,
            "addOptions": {
                "monitor": "all",
                "searchForMissingAlbums": False,
            },
        }
        try:
            return self._post("/api/v1/artist", payload)
        except DuplicateArtist:
            return None

_CREDIT_SPLIT = re.compile(
    r"\s*(?:,|&|/|\+|\bfeat\.?\b|\bfeaturing\b|\bwith\b|\band\b|\bvs\.?\b)\s*", re.I
)

def _normalise(name):
    name = unicodedata.normalize("NFKD", name)
    name = re.sub(r"[^\w\s]", "", name)
    name = re.sub(r"(?<=\w)\s+and\s+(?=\w)", " ", name, flags=re.I)
    return re.sub(r"\s+", " ", name).strip().lower()

def pick_best_match(name, results):
    if not results:
        return None
    lower = name.lower()
    norm = _normalise(name)
    for r in results:
        if r.get("artistName", "").lower() == lower:
            return r
    if not norm:
        return None
    src_has_and = re.search(r"\band\b", name, re.I) is not None
    fallback = None
    for r in results:
        cand = r.get("artistName", "")
        if _normalise(cand) != norm:
            continue
        if (re.search(r"\band\b", cand, re.I) is not None) == src_has_and:
            return r
        fallback = fallback or r
    if fallback:
        return fallback
    segments = [s for s in (_normalise(x) for x in _CREDIT_SPLIT.split(name)) if s]
    if len(segments) > 1:
        for r in results:
            if _normalise(r.get("artistName", "")) == segments[0]:
                return r
    for r in results:
        cand = _normalise(r.get("artistName", ""))
        if cand and difflib.SequenceMatcher(None, norm, cand).ratio() >= 0.95:
            return r
    return None

def parse_apple_music(library_path):
    if not os.path.exists(library_path):
        sys.exit(
            f"[error] Apple Music library not found at {library_path}\n"
            "Export it: Music.app → File → Library → Export Library…"
        )
    with open(library_path, "rb") as f:
        data = plistlib.load(f)

    tracks = data.get("Tracks", {})
    artists = set()
    for track in tracks.values():
        artist = track.get("Album Artist") or track.get("Artist") or ""
        artist = artist.strip()
        if artist:
            artists.add(artist)
    return artists

class _CallbackHandler(http.server.BaseHTTPRequestHandler):
    code = None
    error = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if "code" in qs:
            _CallbackHandler.code = qs["code"][0]
            msg = b"<html><body><h2>Authenticated! You can close this tab.</h2></body></html>"
        elif "error" in qs:
            _CallbackHandler.error = qs["error"][0]
            msg = b"<html><body><h2>Authentication failed. Check the terminal.</h2></body></html>"
        else:
            msg = b"<html><body><h2>Waiting...</h2></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(msg)

    def log_message(self, *args):
        pass

def _spotify_auth(client_id):
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()

    auth_url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": SPOTIFY_REDIRECT,
            "scope": SPOTIFY_SCOPES,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        },
        quote_via=urllib.parse.quote,
    )

    server = http.server.HTTPServer(("127.0.0.1", 8888), _CallbackHandler)
    t = Thread(target=server.serve_forever)
    t.daemon = True
    t.start()

    print("[spotify] Opening browser for authorization…")
    webbrowser.open(auth_url)
    print(f"[spotify] If the browser didn't open, visit:\n  {auth_url}")

    deadline = time.time() + 120
    while time.time() < deadline:
        if _CallbackHandler.code or _CallbackHandler.error:
            break
        time.sleep(0.5)
    server.shutdown()

    if _CallbackHandler.error:
        sys.exit(f"[error] Spotify auth failed: {_CallbackHandler.error}")
    if not _CallbackHandler.code:
        sys.exit("[error] Spotify auth timed out (120s). Re-run to try again.")

    token_data = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "code": _CallbackHandler.code,
        "redirect_uri": SPOTIFY_REDIRECT,
        "client_id": client_id,
        "code_verifier": verifier,
    }).encode()
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=token_data,
        method="POST",
    )
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=30) as r:
        tok = json.load(r)
    print(f"[spotify] Token scopes granted: {tok.get('scope', '(none)')}")
    return tok["access_token"]

def _spotify_get(token, url):
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "2"))
                time.sleep(wait)
                continue
            raise
    return {}

def _collect_artists_from_pages(token, first_url, item_key="items"):
    artists = set()
    url = first_url
    while url:
        data = _spotify_get(token, url)
        for item in data.get(item_key, []):
            track = item.get("track") or item
            for art in track.get("artists", []):
                name = art.get("name", "").strip()
                if name:
                    artists.add(name)
        url = data.get("next")
        time.sleep(0.1)
    return artists

def fetch_spotify_artists(client_id):
    token = _spotify_auth(client_id)
    artists = set()

    print("[spotify] Fetching saved tracks…")
    saved = _collect_artists_from_pages(
        token, "https://api.spotify.com/v1/me/tracks?limit=50"
    )
    artists |= saved
    print(f"[spotify]   {len(saved)} artists from saved tracks")

    print("[spotify] Fetching playlists…")
    pl_data = _spotify_get(token, "https://api.spotify.com/v1/me/playlists?limit=50")
    playlists = pl_data.get("items", [])
    next_pl = pl_data.get("next")
    while next_pl:
        pl_data = _spotify_get(token, next_pl)
        playlists.extend(pl_data.get("items", []))
        next_pl = pl_data.get("next")

    for pl in playlists:
        pl_name = pl.get("name", "?")
        tracks_url = pl.get("tracks", {}).get("href", "") + "?limit=100"
        pl_artists = _collect_artists_from_pages(token, tracks_url)
        artists |= pl_artists
        print(f"[spotify]   playlist '{pl_name}': {len(pl_artists)} artists")

    return artists

def get_lidarr_api_key(arg_key):
    if arg_key:
        return arg_key
    if "LIDARR_API_KEY" in os.environ:
        return os.environ["LIDARR_API_KEY"]
    try:
        result = subprocess.run(
            ["op", "read", OP_PATH],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    sys.exit(
        "[error] Could not get Lidarr API key. Provide it via:\n"
        "  --lidarr-api-key KEY\n"
        "  LIDARR_API_KEY env var\n"
        "  1Password CLI (op) signed in"
    )

def main():
    parser = argparse.ArgumentParser(
        description="Import Apple Music + Spotify artists into Lidarr"
    )
    parser.add_argument("--library", default=DEFAULT_LIBRARY,
                        help=f"Apple Music XML path (default: {DEFAULT_LIBRARY})")
    parser.add_argument("--no-apple-music", action="store_true",
                        help="Skip Apple Music source")
    parser.add_argument("--spotify", action="store_true",
                        help="Enable Spotify import (OAuth2 browser flow)")
    parser.add_argument("--spotify-client-id",
                        default=os.environ.get("SPOTIFY_CLIENT_ID"),
                        help="Spotify app client ID")
    parser.add_argument("--lidarr-api-key", help="Lidarr API key")
    parser.add_argument("--lidarr-url", default=LIDARR_URL)
    parser.add_argument("--root-folder", default=LIDARR_ROOT_FOLDER)
    parser.add_argument("--quality-profile", default=None)
    parser.add_argument("--metadata-profile", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--rate-limit", type=float, default=0.5)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    if not args.no_apple_music and not args.spotify:
        pass
    if args.spotify and not args.spotify_client_id:
        sys.exit(
            "[error] --spotify requires --spotify-client-id or SPOTIFY_CLIENT_ID env.\n"
            "Create a free app at https://developer.spotify.com/dashboard\n"
            "and add http://localhost:8888/callback as a Redirect URI."
        )

    api_key = get_lidarr_api_key(args.lidarr_api_key)
    client = LidarrClient(args.lidarr_url, api_key, dry_run=args.dry_run)

    apple_artists: set = set()
    spotify_artists: set = set()

    if not args.no_apple_music:
        print(f"[apple music] Parsing {args.library}…")
        apple_artists = parse_apple_music(args.library)
        print(f"[apple music] {len(apple_artists)} unique artists")

    if args.spotify:
        spotify_artists = fetch_spotify_artists(args.spotify_client_id)
        print(f"[spotify] {len(spotify_artists)} unique artists total")

    all_artists = apple_artists | spotify_artists
    if not all_artists:
        sys.exit("[error] No artists found from any source.")

    print(f"\n--- Sources ---")
    if not args.no_apple_music:
        print(f"  Apple Music : {len(apple_artists)}")
    if args.spotify:
        print(f"  Spotify     : {len(spotify_artists)}")
    print(f"  Combined    : {len(all_artists)}")

    print("\n[lidarr] Fetching profiles and existing artists…")
    quality_id = client.get_quality_profile_id(args.quality_profile)
    metadata_id = client.get_metadata_profile_id(args.metadata_profile)
    existing = client.get_existing_artists()
    print(f"[lidarr] {len(existing)} artists already in library")

    sorted_artists = sorted(all_artists, key=str.lower)
    total = len(sorted_artists)
    added = skipped = not_found = errors = 0

    print(f"\n[lidarr] Importing {total} artists{'  (DRY RUN)' if args.dry_run else ''}…\n")

    for i, name in enumerate(sorted_artists, 1):
        width = len(str(total))
        prefix = f"[{i:{width}}/{total}]"

        if _normalise(name) and _normalise(name) in existing:
            if args.verbose:
                print(f"{prefix} skip (exists): {name}")
            skipped += 1
            continue

        results = client.lookup_artist(name)
        match = pick_best_match(name, results)

        if not match:
            print(f"{prefix} not found on MusicBrainz: {name}")
            not_found += 1
            continue

        matched_name = match.get("artistName", name)
        mbid = match.get("foreignArtistId", "?")

        if matched_name.lower() != name.lower():
            print(f"{prefix} fuzzy match '{name}' → '{matched_name}' ({mbid})")
        elif args.verbose:
            print(f"{prefix} {name} ({mbid})")

        if _normalise(matched_name) and _normalise(matched_name) in existing:
            if args.verbose:
                print(f"{prefix} skip (exists as '{matched_name}'): {name}")
            if _normalise(name): existing.add(_normalise(name))
            skipped += 1
            continue

        if args.dry_run:
            print(f"{prefix} DRY RUN: would add '{matched_name}'")
            if _normalise(matched_name): existing.add(_normalise(matched_name))
            added += 1
            continue

        try:
            result = client.add_artist(match, quality_id, metadata_id, args.root_folder)
            if _normalise(name): existing.add(_normalise(name))
            if _normalise(matched_name): existing.add(_normalise(matched_name))
            if result is None:
                skipped += 1
            else:
                print(f"{prefix} added: {matched_name}")
                added += 1
        except Exception as e:
            print(f"{prefix} error adding '{name}': {e}")
            errors += 1

        time.sleep(args.rate_limit)

    print(f"\n--- Lidarr Import {'(DRY RUN) ' if args.dry_run else ''}---")
    print(f"  Already in Lidarr : {skipped}")
    print(f"  Added             : {added}")
    print(f"  Not found (MB)    : {not_found}")
    print(f"  Errors            : {errors}")
    if args.dry_run:
        print("\n  No changes made (dry run).")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[interrupted] Partial import complete. Re-run to continue — already-added artists are skipped.")
        sys.exit(1)
