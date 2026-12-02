"""Exercise the two ASO commands against an isolated app checkout."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import Mock


commands = runpy.run_path(str(Path(__file__).with_name("aso")))
main = commands["main"]
BASELINE = dict(package="com.serbiaOpenData.udahni", locale="sr", title="Udahni",
                short_description="Praćenje polena u Srbiji")


class ListingCommands(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.record = self.repo / "aso/sr.json"
        self.record.parent.mkdir()
        self.write_copy()
        self.git("init", "-q")
        self.git("add", "aso/sr.json")
        self.git("commit", "-qm", "Live baseline")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=ASO Test",
                               "-c", "user.email=aso@example.invalid", *args],
                              check=True, capture_output=True)

    def write_copy(self, **changes):
        self.record.write_text(json.dumps({**BASELINE, **changes}, ensure_ascii=False), encoding="utf-8")

    def run_aso(self, command, *args, fetch=None):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = main([command, "udahni", "--app-dir", str(self.repo), *args], fetch=fetch)
        return code, out.getvalue()

    def write_full(self, value=None):
        manifest = self.repo / "assets/government_sources.json"
        manifest.parent.mkdir(exist_ok=True)
        manifest.write_text(json.dumps({
            "disclaimer": "Ova aplikacija ne predstavlja nijedan državni organ.",
            "sources": [{"label": "Portal", "url": "https://data.gov.rs/sr/datasets/"}],
        }), encoding="utf-8")
        full = self.repo / "aso/sr-full-description.txt"
        full.write_text(value or ("Podaci za Srbiju.\n"
                                "Ova aplikacija ne predstavlja nijedan državni organ.\n"
                                "\n"
                                "Izvor: https://data.gov.rs/sr/datasets/\n"), encoding="utf-8")
        return full

    def test_new_full_description_against_baseline_without_file(self):
        self.write_full()
        code, log = self.run_aso("check", "--fields", "full_description", "--base", "HEAD")
        self.assertEqual(code, 0, log)
        self.assertIn("full_description\n  - \n", log)
        self.assertIn("Out-of-scope listing fields: full_description", self.run_aso("check")[1])
        self.assertIn("Out-of-scope listing fields: title",
                      self._change_title_and_check_full())

    def _change_title_and_check_full(self):
        self.write_copy(title="Changed")
        return self.run_aso("check", "--fields", "full_description")[1]

    def test_full_description_deletion_and_staged_difference_fail(self):
        full = self.write_full()
        self.git("add", ".")
        self.git("commit", "-qm", "Full listing")
        base = self.git("rev-parse", "HEAD").stdout.decode().strip()
        full.unlink()
        self.assertIn("Out-of-scope listing fields: full_description", self.run_aso("check", "--base", base)[1])
        self.write_full()
        full.write_text(full.read_text() + "Dodatak.\n")
        self.git("add", str(full))
        self.write_full()
        self.assertIn("Staged and working listing copies differ", self.run_aso("check", "--fields", "full_description")[1])

    def test_invalid_full_description_and_missing_source_fail(self):
        valid = self.write_full().read_text()
        for text in [" ", "x" * 4001, valid.replace("https://data.gov.rs/sr/datasets/", "https://other.gov.rs/"),
                     valid.replace("Ova aplikacija", "Aplikacija"), valid + "<b>HTML</b>",
                     valid.replace("\n", "\r\n"), valid + "\x00"]:
            with self.subTest(text=text[:60]):
                full = self.write_full()
                full.write_bytes(text.encode())
                self.assertEqual(self.run_aso("check", "--fields", "full_description")[0], 1)

    def test_full_limit_counts_utf16_units(self):
        self.assertEqual(commands["read_full"]("😀" * 2000), "😀" * 2000)
        with self.assertRaisesRegex(ValueError, "4002 exceeds 4000"):
            commands["read_full"]("😀" * 2001)

    def test_disclaimer_is_a_complete_sentence_in_first_paragraph(self):
        disclaimer = "Ova aplikacija ne predstavlja nijedan državni organ."
        source = "\n\nIzvor: https://data.gov.rs/sr/datasets/\n"
        for paragraph in [disclaimer, "Podaci za Srbiju. " + disclaimer,
                          disclaimer + " Nezavisni izdavač.",
                          "Podaci za Srbiju. " + disclaimer + " Nezavisni izdavač.",
                          "Podaci za Srbiju.\n" + disclaimer + "\nNezavisni izdavač."]:
            with self.subTest(paragraph=paragraph):
                self.write_full(paragraph + source)
                code, log = self.run_aso("check", "--fields", "full_description")
                self.assertEqual(code, 0, log)
        for paragraph in ["Podaci za Srbiju.\n\n" + disclaimer,
                          "Podaci za Srbiju.\n \n" + disclaimer,
                          "Kažemo da " + disclaimer,
                          disclaimer + "Dodatak.",
                          disclaimer.replace("organ.", "organ, prema izdavaču.")]:
            with self.subTest(paragraph=paragraph):
                self.write_full(paragraph + source)
                self.assertIn("complete sentence in the first paragraph",
                              self.run_aso("check", "--fields", "full_description")[1])

    def test_source_url_must_match_whole_url(self):
        full = self.write_full()
        valid = full.read_text()
        url = "https://data.gov.rs/sr/datasets/"
        for other in [url + "other", url + "?other=true", url + "#other", url + ".evil",
                      url.replace("data.gov.rs", "data.gov.rs.evil.com")]:
            with self.subTest(other=other):
                full.write_text(valid.replace(url, other))
                code, log = self.run_aso("check", "--fields", "full_description")
                self.assertEqual(code, 1)
                self.assertIn("missing source URLs", log)

    def test_full_live_comparison_requires_evidence_and_preserves_default(self):
        full = self.write_full()
        expected = full.read_text().strip()
        fetched = Mock(return_value=("https://play.google.com/", {**BASELINE, "full_description": expected}))
        self.assertEqual(self.run_aso("verify-live", "--fields", "full_description", fetch=fetched)[0], 0)
        fetched.return_value = ("https://play.google.com/", BASELINE)
        self.assertEqual(self.run_aso("verify-live", "--fields", "full_description", fetch=fetched)[0], 1)
        self.assertEqual(self.run_aso("verify-live", fetch=fetched)[0], 0)
        fetched.return_value = ("https://play.google.com/", {**BASELINE, "full_description": expected.replace("Podaci", "Drugi")})
        self.assertEqual(self.run_aso("verify-live", "--fields", "full_description", fetch=fetched)[0], 1)

    def test_explorer_source_probe_needs_no_play_metadata(self):
        self.write_full()
        self.record.unlink()
        out = StringIO()
        probe = Mock(return_value="https://data.gov.rs/sr/datasets/")
        with redirect_stdout(out), redirect_stderr(out):
            code = main(["check-sources", "explorer", "--app-dir", str(self.repo)], probe=probe)
        self.assertEqual(code, 0, out.getvalue())
        probe.assert_called_once_with("https://data.gov.rs/sr/datasets/")
        probe.side_effect = OSError("offline")
        with redirect_stdout(out), redirect_stderr(out):
            self.assertEqual(main(["check-sources", "explorer", "--app-dir", str(self.repo)], probe=probe), 1)

    def test_draft_passes_while_stale_public_title_fails(self):
        new = "Udahni – polen u Srbiji"
        self.write_copy(title=new)
        code, log = self.run_aso("check", "--fields", "title")
        self.assertEqual(code, 0)
        self.assertIn("  - Udahni\n  + " + new, log)
        fetched = Mock(return_value=("https://play.google.com/", BASELINE))
        code, log = self.run_aso("verify-live", "--country", "RS", fetch=fetched)
        self.assertEqual(code, 1)
        self.assertIn("expected: " + repr(new), log)
        self.assertIn("observed: 'Udahni'", log)
        fetched.assert_called_once_with(BASELINE["package"], "sr", "RS")
        fetched.return_value = ("https://play.google.com/", {**BASELINE, "title": new})
        self.assertEqual(self.run_aso("verify-live", fetch=fetched)[0], 0)

    def test_scoped_check_catches_committed_and_staged_changes(self):
        self.write_copy(title="Polen u Srbiji")
        self.git("commit", "-qam", "New title")
        self.write_copy(title="Polen u Srbiji", short_description="Izmenjeni opis")
        self.git("add", "aso/sr.json")
        code, log = self.run_aso("check", "--fields", "title")
        self.assertEqual(code, 1)
        self.assertIn("+ Polen u Srbiji", log)
        self.assertIn("Out-of-scope listing fields: short_description", log)

    def test_missing_live_evidence(self):
        fetched = Mock(return_value=("https://play.google.com/", {"title": "Udahni"}))
        code, log = self.run_aso("verify-live", fetch=fetched)
        self.assertEqual(code, 1)
        self.assertIn("observed: unavailable", log)
        self.assertEqual(self.run_aso("verify-live", "--fields", "title", fetch=fetched)[0], 0)
        code, log = self.run_aso("verify-live", fetch=Mock(side_effect=OSError("offline")))
        self.assertEqual(code, 1)
        self.assertIn("Could not verify", log)
        self.assertIn("expected: 'Udahni'", log)

    def test_reverted_working_file_cannot_mask_a_different_staged_listing(self):
        self.write_copy(short_description="Staged change")
        self.git("add", "aso/sr.json")
        self.write_copy(title="Udahni – polen")
        code, log = self.run_aso("check", "--fields", "title")
        self.assertEqual(code, 1)
        self.assertIn("Staged and working listing copies differ", log)

    def test_wrong_manifest_and_invalid_copy_fail(self):
        for change in [dict(package="com.other"), dict(locale="en"), dict(title=" "),
                       dict(title="š" * 31), dict(short_description="x" * 81),
                       dict(unknown="text"), dict(title="Udahni\ndanas")]:
            with self.subTest(change=change):
                self.write_copy(**change)
                self.assertNotEqual(self.run_aso("check")[0], 0)
        self.record.write_text('{"title":"Udahni","title":"Other"}', encoding="utf-8")
        self.assertIn("Duplicate listing field", self.run_aso("check")[1])

    def test_change_in_another_locale_is_flagged(self):
        (self.record.parent / "en.json").write_text("{}", encoding="utf-8")
        code, log = self.run_aso("check")
        self.assertEqual(code, 1)
        self.assertIn("aso/en.json", log)

    def test_invalid_baseline_and_unchanged_copy_are_distinguishable(self):
        self.assertEqual(self.run_aso("check", "--base", "absent-ref")[0], 1)
        code, log = self.run_aso("check", "--base", "HEAD")
        self.assertEqual(code, 0)
        self.assertIn("Listing copy unchanged", log)


if __name__ == "__main__":
    unittest.main()
