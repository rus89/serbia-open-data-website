"""Read title and short description from a fresh public Google Play page."""

import json
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen


MAX_RESPONSE_BYTES = 3 * 1024 * 1024


def _language(value):
    return value.replace("_", "-").lower() if isinstance(value, str) else ""


def _validate_request(package, locale, country):
    if not isinstance(package, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+", package):
        raise ValueError("Invalid Android package ID")
    if not isinstance(locale, str) or not re.fullmatch(r"[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*", locale):
        raise ValueError("Invalid Play locale")
    if not isinstance(country, str) or not re.fullmatch(r"[A-Z]{2}", country):
        raise ValueError("Country must be a two-letter uppercase country code")


def _matches_url(url, package, locale, country, require_country=False):
    if not isinstance(url, str):
        return False
    parts = urlsplit(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    return (
        parts.scheme == "https"
        and parts.netloc == "play.google.com"
        and (parts.path == "/store/apps/details" or parts.path.startswith("/store/apps/details/"))
        and query.get("id") == [package]
        and len(query.get("hl", [])) == 1
        and _language(query["hl"][0]) == _language(locale)
        and (query.get("gl") == [country] or (not require_country and "gl" not in query))
    )


class _ListingHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.languages = []
        self.canonicals = []
        self.descriptions = []
        self.headings = []
        self.structured_data = []
        self._heading = None
        self._json = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.languages.append(attrs.get("lang", ""))
        if tag == "link" and "canonical" in attrs.get("rel", "").split():
            self.canonicals.append(attrs.get("href", ""))
        if tag == "meta" and attrs.get("itemprop") == "description":
            self.descriptions.append(attrs.get("content", ""))
        if tag == "h1":
            self._heading = []
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._json = []

    def handle_data(self, data):
        if self._heading is not None:
            self._heading.append(data)
        if self._json is not None:
            self._json.append(data)

    def handle_endtag(self, tag):
        if tag == "h1" and self._heading is not None:
            self.headings.append("".join(self._heading))
            self._heading = None
        if tag == "script" and self._json is not None:
            try:
                data = json.loads("".join(self._json))
            except json.JSONDecodeError as error:
                raise ValueError("Public listing contains invalid structured data") from error
            self.structured_data.extend(data if isinstance(data, list) else [data])
            self._json = None


def parse_listing(document, package, locale, country, response_url):
    """Fail closed when the requested rendition cannot be corroborated.

    This verifies what Play publicly serves for hl/gl. Google may serve its
    default listing when a publisher has no translation for the requested locale.
    The page cannot prove that an explicit Console translation exists.
    """
    _validate_request(package, locale, country)
    if not _matches_url(response_url, package, locale, country, require_country=True):
        raise ValueError("Google Play redirected away from the requested package, locale, or country")
    page = _ListingHTML()
    page.feed(document)
    if len(page.languages) != 1 or _language(page.languages[0]) != _language(locale):
        raise ValueError("Public page language differs from the requested locale")
    if len(page.canonicals) != 1 or not _matches_url(page.canonicals[0], package, locale, country):
        raise ValueError("Public canonical URL does not identify the requested package, locale, and country")
    applications = [data for data in page.structured_data if isinstance(data, dict)
                    and data.get("@type") == "SoftwareApplication"]
    if len(applications) != 1 or not _matches_url(applications[0].get("url", ""), package, locale, country):
        raise ValueError("Public structured data does not identify the requested application")
    data = applications[0]
    fields = {}
    evidence = [("title", data.get("name"), page.headings),
                ("short_description", data.get("description"), page.descriptions)]
    for name, value, corroboration in evidence:
        if isinstance(value, str) and value.strip() and corroboration == [value]:
            fields[name] = value
    if not fields:
        raise ValueError("No public listing fields could be corroborated")
    return fields


def fetch_listing(package, locale, country):
    """Return the requested storefront URL and individually verified public fields.

    Every invocation requests the public page. HTTP failures, blocked access,
    unexpected redirects, and unsupported page layouts fail verification.
    Missing or conflicting fields are omitted. Callers must require every field
    they intend to verify before reporting success.
    """
    _validate_request(package, locale, country)
    url = "https://play.google.com/store/apps/details?" + urlencode(
        {"id": package, "hl": locale, "gl": country}
    )
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; SerbiaOpenData-ASO-check/1.0)",
        "Accept-Language": locale.replace("_", "-"),
        "Cache-Control": "no-cache",
    })
    with urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise ValueError(f"Google Play returned HTTP {response.status}")
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Google Play did not return an HTML listing")
        raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError("Google Play response exceeds the supported size")
        document = raw.decode("utf-8", errors="strict")
        return url, parse_listing(document, package, locale, country, response.geturl())
