"""Regression checks for public listing identity and corroboration."""

import json
import unittest
from html import escape
from pathlib import Path
from unittest.mock import patch

from aso_storefront import fetch_listing, parse_listing, normalize_full_text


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


def full_listing(markup="Prvi pasus.<br><br>Drugi &amp; treći.", app_change=None):
    app = [None] * 78
    app[0] = ["Udahni"]
    app[72] = [[None, markup]]
    app[73] = [[None, "Praćenje polena & alergena u Srbiji"]]
    app[77] = [PACKAGE]
    if app_change:
        app_change(app)
    payload = [None, [None, None, app]]
    script = ('<script class="ds:5">AF_initDataCallback({key: \'ds:5\', hash: \'12\', data:' +
              json.dumps(payload) + ', sideChannel: {}});</script>')
    return listing() + '<div data-g-id="description">' + markup + '</div>' + script


class ParseListingTests(unittest.TestCase):
    def parse(self, document, response_url=URL):
        return parse_listing(document, PACKAGE, "sr", "RS", response_url)

    def test_reads_unicode_and_html_entities(self):
        self.assertEqual(self.parse(listing(title="Udahni – polen u Srbiji")), {
            "title": "Udahni – polen u Srbiji",
            "short_description": "Praćenje polena & alergena u Srbiji",
        })

    def test_corroborates_full_description_and_normalizes_rendering_whitespace(self):
        self.assertEqual(self.parse(full_listing())["full_description"], "Prvi pasus.\n\nDrugi & treći.")
        self.assertEqual(self.parse(full_listing("<b>Prvi</b><br/>  Drugi&nbsp; red."))["full_description"],
                         "Prvi\nDrugi red.")
        self.assertEqual(normalize_full_text(" Prvi  red.\r\n\n  Drugi red.\n"), "Prvi red.\n\nDrugi red.")

    def test_reads_actual_serbian_play_excerpt(self):
        document = Path(__file__).with_name("fixtures").joinpath("geoagro-sr-excerpt.html").read_text()
        package = "com.serbiaOpenData.rpg_claude"
        observed = parse_listing(document, package, "sr", "RS", URL.replace(PACKAGE, package))
        self.assertEqual(observed["title"], "GeoAgro Srbija")
        self.assertTrue(observed["full_description"].startswith("Aplikacija prikazuje podatke o registrovanim"))
        self.assertTrue(observed["full_description"].endswith("otvorenih podataka Republike Srbije."))
        self.assertIn("\n\nFunkcionalnosti:\n- Pregled", observed["full_description"])

    def test_omits_full_description_for_unverified_or_changed_schema(self):
        changes = [lambda a: a.__setitem__(77, ["com.other.app"]),
                   lambda a: a.__setitem__(0, ["Other title"]),
                   lambda a: a.__setitem__(73, [[None, "Other short"]]),
                   lambda a: a.__setitem__(72, [[None, "Different full"]]),
                   lambda a: a.__setitem__(72, [[None, "Prvi pasus."], [None, "Extra"]]),
                   lambda a: a.__setitem__(72, None)]
        for change in changes:
            with self.subTest(change=change):
                self.assertNotIn("full_description", self.parse(full_listing(app_change=change)))
        documents = [full_listing().replace('class="ds:5"', 'class="ds:other"'),
                     full_listing().replace('data-g-id="description"', 'data-g-id="other"'),
                     full_listing().replace('data-g-id="description"', 'data-g-id="description" hidden'),
                     full_listing().replace('data-g-id="description"', 'data-g-id="description" style="display:none"'),
                     full_listing().replace("Prvi pasus.", "Different", 1),
                     full_listing() + '<div data-g-id="description">Prvi pasus.</div>',
                     full_listing() + full_listing()[full_listing().index('<script class="ds:5"'):],
                     full_listing().replace(", sideChannel: {}});", ", sideChannel: {unsafe:true}});"),
                     full_listing('<script>Prvi</script>'),
                     full_listing('<span hidden>Prvi</span>')]
        for document in documents:
            with self.subTest(document=document[-100:]):
                self.assertNotIn("full_description", self.parse(document))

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
