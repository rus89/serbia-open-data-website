"""Offline source-manifest and HTTP probe regression checks."""

from email.message import Message
from io import BytesIO
import json
import unittest
from unittest.mock import Mock, patch

from aso_sources import DISCLAIMER, _OfficialRedirects, official_url, probe_source, read_sources


URL = "https://data.gov.rs/sr/datasets/"


class SourceTests(unittest.TestCase):
    def manifest(self, **changes):
        return json.dumps({"disclaimer": DISCLAIMER,
                           "sources": [{"label": "Portal", "url": URL}], **changes})

    def test_accepts_manifest_and_rejects_missing_or_ambiguous_fields(self):
        self.assertEqual(read_sources(self.manifest())["sources"][0]["url"], URL)
        for raw in [self.manifest(disclaimer="Other"), self.manifest(sources=[]),
                    self.manifest(sources=[{"label": " ", "url": URL}]),
                    self.manifest(sources=[{"label": "Portal", "url": URL, "extra": True}]),
                    self.manifest(sources=[{"label": "A", "url": URL}, {"label": "B", "url": URL}]),
                    self.manifest(extra=True), '{"sources":[],"sources":[]}']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                read_sources(raw)

    def test_rejects_unofficial_unsafe_or_non_https_urls(self):
        for url in ["http://data.gov.rs/", "https://data.gov.rs.evil.com/", "https://example.com/",
                    "https://data.gov.rs@evil.com/", "https://user@data.gov.rs/", "https://data.gov.rs:8443/",
                    "https://data.gov.rs/#section", "https://data.gov.rs/\nfoo", "https://data.gov.rs/\x00", None]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                official_url(url)

    def test_redirect_is_rejected_before_requesting_unofficial_host(self):
        with self.assertRaises(ValueError):
            _OfficialRedirects().redirect_request(None, None, 302, "Found", {}, "https://evil.com/")

    def response(self, body=b"<html><title>Portal otvorenih podataka</title><body>Podaci institucija Republike Srbije.</body></html>",
                 status=200, content_type="text/html", url=URL):
        response = BytesIO(body)
        response.status = status
        response.headers = Message()
        response.headers["Content-Type"] = content_type
        response.geturl = lambda: url
        return response

    def test_successful_probe_and_errors_fail_closed(self):
        with patch("aso_sources.build_opener") as opener:
            opener.return_value.open.return_value = self.response()
            self.assertEqual(probe_source(URL), URL)
            cases = [dict(status=404), dict(content_type="application/json"), dict(body=b""),
                     dict(body=b"<html><body>Just a moment. Checking your browser before proceeding.</body></html>"),
                     dict(url="https://example.com/"), dict(body=b"\xff"),
                     dict(body=b"x" * (3 * 1024 * 1024 + 1))]
            for case in cases:
                with self.subTest(case=str(case)[:100]), self.assertRaises((ValueError, UnicodeError)):
                    opener.return_value.open.return_value = self.response(**case)
                    probe_source(URL)


if __name__ == "__main__":
    unittest.main()
