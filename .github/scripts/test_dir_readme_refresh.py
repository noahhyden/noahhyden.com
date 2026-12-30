"""dir_readme_refresh.py against a real throwaway origin, with gh and the generator faked."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dir_readme_refresh as mod


class RefreshTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo, origin = Path(tmp.name) / "work", Path(tmp.name) / "origin.git"
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_"))}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t")
        env.update(GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(os.chdir, os.getcwd())
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", origin], check=True)
        subprocess.run(["git", "clone", "-q", origin, self.repo], check=True, capture_output=True)
        os.chdir(self.repo)
        for name in ("README.md", "other.txt"):
            Path(name).write_text("old\n")
        for args in (
            ["checkout", "-qb", "main"],
            ["add", "."],
            ["commit", "-qm", "base"],
            ["push", "-q", "origin", "main"],
        ):
            subprocess.run(["git", *args], check=True)

    def refresh(self, edits: tuple[str, ...], conclusion: str | None) -> tuple[int, list[str]]:
        """Runs main() once; returns its exit code and the gh commands in order."""
        real_run, calls = mod.run, []

        def run(*cmd, check=True):
            if cmd[0] != "gh":
                return real_run(*cmd, check=check)
            calls.append(" ".join(cmd[1:3]))
            out = ""
            if cmd[1:3] == ("pr", "list"):
                out = json.dumps([{"number": 3, "headRefName": f"{mod.PREFIX}old"}])
            if cmd[1:3] == ("run", "list"):
                sha = real_run("git", "rev-parse", "HEAD").stdout.strip()
                out = json.dumps(
                    [{"headSha": sha, "status": "completed", "conclusion": conclusion}]
                )
            return subprocess.CompletedProcess(cmd, 0, out, "")

        def edit():
            return [Path(n).write_text("new\n") for n in edits]

        with mock.patch.object(mod, "run", run), mock.patch.object(mod, "regenerate", edit):
            return mod.main(), calls

    def test_nothing_changed_touches_nothing_on_github(self) -> None:
        self.assertEqual(self.refresh((), "success"), (0, []))

    def test_green_guards_merge_only_the_readmes(self) -> None:
        rc, calls = self.refresh(("README.md", "other.txt"), "success")
        self.assertEqual(rc, 0)
        self.assertEqual(
            calls, ["pr list", "pr create", "pr close", "workflow run", "run list", "pr merge"]
        )
        diff = mod.run("git", "diff", "--name-only", "origin/main", "HEAD").stdout
        self.assertEqual(diff, "README.md\n")

    def test_red_guards_do_not_merge(self) -> None:
        rc, calls = self.refresh(("README.md",), "failure")
        self.assertEqual(rc, 1)
        self.assertNotIn("pr merge", calls)

    def test_no_result_in_time_does_not_merge(self) -> None:
        with mock.patch.object(mod, "WAIT_S", 0):
            rc, calls = self.refresh(("README.md",), "success")
        self.assertEqual(rc, 1)
        self.assertNotIn("pr merge", calls)


if __name__ == "__main__":
    unittest.main()
