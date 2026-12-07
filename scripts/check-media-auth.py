import json
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

TAILNET = "__HOMELAB_SITE_TAILNET_DOMAIN_2__"
ISSUER = f"https://tsidp.{TAILNET}"


class FrontendScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        source = dict(attrs).get("src")
        if tag == "script" and source:
            self.sources.append(source)


def read_json(url):
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def check_frontend(url, *, required_html=None):
    parser = FrontendScripts()
    with urlopen(url, timeout=10) as response:
        document = response.read().decode("utf-8")
        document_url = response.url

    if required_html is not None and required_html not in document:
        raise RuntimeError(f"{url} did not serve the expected frontend")
    parser.feed(document)
    script_urls = [urljoin(document_url, source) for source in parser.sources]
    scripts = [
        script
        for script in script_urls
        if urlsplit(script).netloc == urlsplit(url).netloc
    ]
    if not scripts:
        raise RuntimeError(f"{url} has no same-origin frontend scripts")
    for script in scripts:
        with urlopen(script, timeout=10) as response:
            if not response.headers.get_content_type().endswith("/javascript"):
                raise RuntimeError(f"{script} did not return JavaScript")
    print(f"{url} served its frontend and {len(scripts)} JavaScript files")


def main():
    check_frontend(
        f"https://audiobookshelf.{TAILNET}/", required_html="window.NH_CONFIG="
    )
    for app in ("grimmory", "shelfmark"):
        check_frontend(f"https://{app}.{TAILNET}/")

    discovery = read_json(f"{ISSUER}/.well-known/openid-configuration")
    if discovery["issuer"] != ISSUER or not read_json(discovery["jwks_uri"])["keys"]:
        raise RuntimeError(
            "tsidp did not advertise the expected issuer and signing keys"
        )

    audiobookshelf = read_json(f"https://audiobookshelf.{TAILNET}/status")
    if set(audiobookshelf["authMethods"]) != {"local", "openid"}:
        raise RuntimeError("Audiobookshelf requires both local and OpenID sign-in")
    shelfmark = read_json(f"https://shelfmark.{TAILNET}/api/auth/check")
    if shelfmark["auth_mode"] != "oidc" or not shelfmark["auth_required"]:
        raise RuntimeError("Shelfmark requires OIDC authentication")
    print("Private issuer and media login settings responded as expected")


if __name__ == "__main__":
    main()
