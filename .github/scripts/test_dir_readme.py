"""dir_readme.py against a throwaway repository."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dir_readme as dr

CONFIG = """\
depth: 2
max_lines: 200
review_after_days: 180
exclude:
  - path: .github
    reason: front page
exclude_names:
  - name: AGENTS.d
    reason: rules
"""


class DirReadmeTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "work"
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t")
        env.update(GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        for patch in (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(dr, "REPO", self.root),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        for rel in ("apps/site/src/a.ts", ".github/workflows/w.yml", "AGENTS.d/r.md"):
            self.write(rel, "x\n")
        self.write(dr.CONFIG, CONFIG)
        self.git("init", "-q", "-b", "main")
        self.commit()

    def write(self, rel: str, text: str) -> None:
        (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / rel).write_text(text)

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", "add (#4)")

    def init(self) -> None:
        self.assertEqual(dr.main(["generate", "--write", "--init"]), 0)
        self.commit()
        dr.main(["generate", "--write"])

    def test_required_directories_skip_exemptions_and_depth_three(self) -> None:
        self.assertEqual(
            dr.required_dirs(dr.load_config(), dr.tracked_files()),
            [".", "apps", "docs", "apps/site"],
        )

    def test_generate_converges_and_check_passes(self) -> None:
        self.init()
        self.assertEqual(dr.main(["generate"]), 0)
        self.assertEqual(dr.main(["check"]), 0)
        self.assertIn("/pull/4)", (self.root / "apps/README.md").read_text())

    def test_stale_block_is_reported_by_generate_but_not_by_check(self) -> None:
        self.init()
        self.write("apps/new.txt", "x\n")
        self.commit()
        self.assertEqual(dr.main(["generate"]), 1)
        self.assertEqual(dr.main(["check"]), 0)

    def test_unmerged_directory_gets_the_placeholder(self) -> None:
        self.git("checkout", "-qb", "feat")
        self.write("packages/p/x.py", "x\n")
        self.commit()
        self.assertEqual(dr.main(["generate", "--write", "--init", "packages"]), 0)
        self.assertIn(dr.PENDING_PROVENANCE, (self.root / "packages/README.md").read_text())

    def test_check_fails_on_missing_readme_and_dead_path(self) -> None:
        self.assertEqual(dr.main(["check"]), 1)
        self.init()
        with (self.root / "README.md").open("a") as f:
            f.write("See `no/such.py`.\n")
        self.assertEqual(dr.main(["check"]), 1)

    def test_refuses_zero_files(self) -> None:
        self.git("rm", "-rq", "--cached", ".")
        self.assertEqual(dr.main(["check"]), 1)

    def test_refuses_shallow_history(self) -> None:
        self.commit_empty()
        shallow = self.root.parent / "shallow"
        self.git("clone", "-q", "--depth", "1", self.root.as_uri(), str(shallow))
        with mock.patch.object(dr, "REPO", shallow):
            self.assertEqual(dr.main(["generate", "--write"]), 1)

    def commit_empty(self) -> None:
        self.git("commit", "-qm", "more", "--allow-empty")


if __name__ == "__main__":
    unittest.main()
