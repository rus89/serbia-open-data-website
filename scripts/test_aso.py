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


main = runpy.run_path(str(Path(__file__).with_name("aso")))["main"]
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
