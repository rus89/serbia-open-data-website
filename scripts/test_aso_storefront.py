"""Regression checks for public listing identity and corroboration."""

import json
import unittest
from html import escape
from unittest.mock import patch

from aso_storefront import fetch_listing, parse_listing


PACKAGE = "com.serbiaOpenData.udahni"
URL = f"https://play.google.com/store/apps/details?id={PACKAGE}&hl=sr&gl=RS"


def listing(title="Udahni", description="Praćenje polena & alergena u Srbiji"):
    data = {"@type": "SoftwareApplication", "name": title,
            "url": URL, "description": description}
    return (
        '<html lang="sr"><head><link rel="canonical" href="' + escape(URL) + '">'
        '<script type="application/ld+json">' + json.dumps(data) + '</script></head>'
        '<body><h1><span itemprop="name">' + escape(title) + '</span></h1>'
        '<meta itemprop="description" content="' + escape(description) + '"></body></html>'
    )


class ParseListingTests(unittest.TestCase):
    def parse(self, document, response_url=URL):
        return parse_listing(document, PACKAGE, "sr", "RS", response_url)

    def test_reads_unicode_and_html_entities(self):
        self.assertEqual(self.parse(listing(title="Udahni – polen u Srbiji")), {
            "title": "Udahni – polen u Srbiji",
            "short_description": "Praćenje polena & alergena u Srbiji",
        })

    def test_rejects_wrong_identity_locale_and_country(self):
        for url in [URL.replace(PACKAGE, "com.other.app"), URL.replace("hl=sr", "hl=en"),
                    URL.replace("gl=RS", "gl=US"), URL.replace("play.google.com", "example.com")]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.parse(listing(), url)

    def test_rejects_page_language_fallback(self):
        with self.assertRaisesRegex(ValueError, "language"):
            self.parse(listing().replace('lang="sr"', 'lang="en"'))

    def test_rejects_wrong_canonical_and_structured_package(self):
        for changed in [listing().replace(escape(URL), escape(URL.replace(PACKAGE, "com.other.app")), 1),
                        listing().replace('"url": "' + URL, '"url": "' + URL.replace(PACKAGE, "com.other.app"))]:
            with self.subTest(document=changed), self.assertRaises(ValueError):
                self.parse(changed)

    def test_keeps_verified_title_when_short_description_is_unverified(self):
        for changed in [listing(description=""), listing().replace('itemprop="description"', 'name="description"'),
                        listing().replace('content="Praćenje', 'content="Changed')]:
            with self.subTest(document=changed):
                self.assertEqual(self.parse(changed), {"title": "Udahni"})

    def test_keeps_verified_short_description_when_title_is_unverified(self):
        self.assertEqual(
            self.parse(listing().replace('itemprop="name">Udahni', 'itemprop="name">Old title')),
            {"short_description": "Praćenje polena & alergena u Srbiji"},
        )

    def test_rejects_page_when_neither_field_can_be_verified(self):
        with self.assertRaisesRegex(ValueError, "No public listing fields"):
            self.parse(listing(description="").replace('itemprop="name">Udahni', 'itemprop="name">Old title'))

    def test_rejects_explicit_wrong_country_in_canonical_or_schema(self):
        for changed in [listing().replace(escape(URL), escape(URL.replace("gl=RS", "gl=US")), 1),
                        listing().replace('"url": "' + URL, '"url": "' + URL.replace("gl=RS", "gl=US"))]:
            with self.subTest(document=changed), self.assertRaises(ValueError):
                self.parse(changed)

    def test_accepts_google_omitting_country_from_canonical_and_schema(self):
        document = listing().replace('&amp;gl=RS', '').replace('&gl=RS', '')
        self.assertEqual(self.parse(document)["title"], "Udahni")

    def test_rejects_error_consent_and_empty_pages(self):
        for document in ["", '<html lang="sr"><h1>Not found</h1></html>', '<html lang="sr">Consent required</html>']:
            with self.subTest(document=document), self.assertRaises(ValueError):
                self.parse(document)

    def test_rejects_ambiguous_duplicate_application(self):
        document = listing()
        with self.assertRaises(ValueError):
            self.parse(document + document)

    def test_rejects_invalid_request_before_network(self):
        with patch("aso_storefront.urlopen") as network:
            for args in [("bad package", "sr", "RS"), (PACKAGE, "sr&hl=en", "RS"), (PACKAGE, "sr", "rs")]:
                with self.subTest(args=args), self.assertRaises(ValueError):
                    fetch_listing(*args)
            network.assert_not_called()


if __name__ == "__main__":
    unittest.main()
