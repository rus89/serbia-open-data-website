"""Validate the shared government-source manifest and probe its official links."""

from html.parser import HTMLParser
import json
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


DISCLAIMER = "Ova aplikacija ne predstavlja nijedan državni organ."
MAX_RESPONSE_BYTES = 3 * 1024 * 1024


def official_url(url):
    if not isinstance(url, str) or not url.isprintable() or any(c.isspace() for c in url):
        raise ValueError("Source URL must be an HTTPS Serbian government URL")
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or
            not parts.hostname.endswith(".gov.rs") or parts.username or parts.password or
            parts.port not in (None, 443) or parts.fragment):
        raise ValueError(f"Source URL must be HTTPS on a .gov.rs host: {url!r}")
    return url


def read_sources(raw):
    def unique(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"Duplicate source field {key!r}")
            data[key] = value
        return data
    data = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(data, dict) or set(data) != {"disclaimer", "sources"} or
            data["disclaimer"] != DISCLAIMER or not isinstance(data["sources"], list) or
            not data["sources"]):
        raise ValueError("Sources must contain the exact disclaimer and a nonempty sources list")
    seen = set()
    for source in data["sources"]:
        if not isinstance(source, dict) or set(source) != {"label", "url"}:
            raise ValueError("Each source must contain exactly label and url")
        label = source["label"]
        if not isinstance(label, str) or not label.strip() or label != label.strip() or not label.isprintable():
            raise ValueError("Source label must be nonblank, trimmed, single-line text")
        url = official_url(source["url"])
        if url in seen:
            raise ValueError(f"Duplicate source URL {url}")
        seen.add(url)
    return data


class _OfficialRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        official_url(newurl)  # Validate before sending a redirected request.
        return super().redirect_request(request, response, code, message, headers, newurl)


class _PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def probe_source(url):
    official_url(url)
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (SerbiaOpenData-source-check/1.0)",
                                    "Cache-Control": "no-cache"})
    with build_opener(_OfficialRedirects()).open(request, timeout=25) as response:
        official_url(response.geturl())
        if response.status != 200:
            raise ValueError(f"Source returned HTTP {response.status}")
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Source did not return an HTML information page")
        raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError("Source page exceeds supported size")
        page = _PageText()
        page.feed(raw.decode(response.headers.get_content_charset() or "utf-8", errors="strict"))
        text = " ".join(" ".join(page.text).split())
        if len(text) < 40 or re.search(r"access denied|captcha|just a moment|page not found|404 not found", text, re.I):
            raise ValueError("Source returned an empty, error, or access-challenge page")
        return response.geturl()
