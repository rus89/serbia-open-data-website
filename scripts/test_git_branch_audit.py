"""Exercise the branch audit against real isolated Git histories."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


AUDIT = Path(__file__).resolve().with_name("git-branch-audit")


class BranchAuditTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.git("init", "-q", "-b", "trunk")
        self.commit("default")
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")

    def git(self, *args, env=None):
        return subprocess.run(
            ["git", "-c", "user.name=Branch Audit Test", "-c",
             "user.email=audit@example.invalid", *args],
            cwd=self.repo, env=env, capture_output=True, text=True, check=True,
        ).stdout

    def commit(self, message, date=None):
        env = os.environ.copy()
        if date:
            env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        self.git("commit", "-q", "--allow-empty", "-m", message, env=env)

    def audit(self, *args):
        return subprocess.run(
            [sys.executable, str(AUDIT), *args],
            cwd=self.repo, capture_output=True, text=True, check=True,
        ).stdout

    def test_only_default_refs_yield_clean_report(self):
        self.assertIn("No merged or inactive working branches found.", self.audit())

    def test_reports_merged_and_inactive_branches_without_mutating_refs(self):
        self.git("branch", "integrated")
        self.git("switch", "-qc", "old")
        self.commit("old work", "2001-01-01T00:00:00Z")
        self.git("update-ref", "refs/remotes/origin/old", "HEAD")
        self.git("switch", "-qc", "active", "trunk")
        self.commit("current work")
        refs_before = self.git("show-ref")
        output = self.audit()
        self.assertIn("merged   refs/heads/integrated", output)
        self.assertIn("inactive refs/heads/old", output)
        self.assertIn("inactive refs/remotes/origin/old", output)
        self.assertNotIn("refs/heads/active", output)
        self.assertNotIn("refs/remotes/origin/HEAD", output)
        self.assertEqual(refs_before, self.git("show-ref"))

    def test_sole_local_branch_is_the_base_without_a_remote(self):
        self.git("symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
        self.git("update-ref", "-d", "refs/remotes/origin/trunk")
        output = self.audit()
        self.assertIn("against refs/heads/trunk", output)
        self.assertIn("No merged or inactive working branches found.", output)

    def test_explicit_base_and_age_threshold(self):
        self.git("switch", "-qc", "older-work")
        self.commit("older work", "2001-01-01T00:00:00Z")
        output = self.audit("--base", "trunk", "--days", "1000000")
        self.assertIn("against refs/heads/trunk", output)
        self.assertNotIn("refs/heads/older-work", output)


if __name__ == "__main__":
    unittest.main()
