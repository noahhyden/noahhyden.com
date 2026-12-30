#!/usr/bin/env python3
"""Regenerates the directory READMEs and lands what changed on main as one bot PR."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

BASE = "main"
# A new branch each run, so nothing an earlier run left behind can conflict with this one.
PREFIX = "bot/dir-readme-refresh-"
TITLE = "docs: refresh generated directory README blocks"
BODY = "Automated run of `dir_readme.py generate --write` by `dir-readme-refresh.yml`."
GUARDS = "pr-guards.yml"
WAIT_S = 20 * 60
POLL_S = 20


def run(*cmd: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if check and res.returncode:
        print(res.stdout + res.stderr, file=sys.stderr)
        res.check_returncode()
    return res


def regenerate() -> None:
    res = run(sys.executable, ".github/scripts/dir_readme.py", "generate", "--write", check=False)
    print(res.stdout + res.stderr)
    if res.returncode:
        # One broken README must not stop the others; a refusal or crash prints no summary line.
        if "file(s) rewritten" not in res.stdout:
            res.check_returncode()
        print("::warning::some READMEs could not be processed; see the list above.")


def guards_conclusion(branch: str, sha: str) -> str | None:
    """Waits for the dispatched guards run on this exact commit; None when time runs out."""
    deadline = time.monotonic() + WAIT_S
    while time.monotonic() < deadline:
        res = run(
            "gh",
            "run",
            "list",
            "--workflow",
            GUARDS,
            "--branch",
            branch,
            "--event",
            "workflow_dispatch",
            "--json",
            "headSha,status,conclusion",
            check=False,
        )
        for found in json.loads(res.stdout) if res.returncode == 0 else []:
            if found["headSha"] == sha and found["status"] == "completed":
                return found["conclusion"]
        time.sleep(POLL_S)
    return None


def older_prs() -> list[int]:
    res = run(
        "gh",
        "pr",
        "list",
        "--base",
        BASE,
        "--state",
        "open",
        "--limit",
        "200",
        "--json",
        "number,headRefName",
    )
    return [p["number"] for p in json.loads(res.stdout) if p["headRefName"].startswith(PREFIX)]


def main() -> int:
    run("git", "fetch", "origin", BASE)
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    branch = f"{PREFIX}{run_id}-{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}"
    run("git", "checkout", "-B", branch, f"origin/{BASE}")
    regenerate()
    run("git", "add", "-u", "--", "*README.md")
    if not run("git", "diff", "--cached", "--quiet", check=False).returncode:
        print("directory READMEs already match main; nothing to do.")
        return 0
    run("git", "commit", "-m", TITLE)
    sha = run("git", "rev-parse", "HEAD").stdout.strip()
    run("git", "push", "origin", branch)
    older = older_prs()
    url = run(
        "gh", "pr", "create", "--base", BASE, "--head", branch, "--title", TITLE, "--body", BODY
    ).stdout.strip()
    # Closed only once the replacement is open, so a failure never leaves none.
    for number in older:
        if run("gh", "pr", "close", str(number), "--delete-branch", check=False).returncode:
            print(f"::warning::could not close the superseded refresh PR #{number}")
    # A PR opened with GITHUB_TOKEN triggers no pull_request workflow, so the guards are dispatched.
    run("gh", "workflow", "run", GUARDS, "--ref", branch)
    conclusion = guards_conclusion(branch, sha)
    if conclusion != "success":
        print(
            f"::error::{GUARDS} on {url} ended {conclusion or 'without a result in time'}; not merging"
        )
        return 1
    run("gh", "pr", "merge", url, "--squash", "--delete-branch", "--match-head-commit", sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
