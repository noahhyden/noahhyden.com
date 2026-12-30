#!/usr/bin/env python3
"""Fails on an emoji or U+2014 in the given files, else in the files changed against --base."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FORBIDDEN = re.compile("[\u2014\u2600-\u27bf\U0001f1e6-\U0001f1ff\U0001f300-\U0001faff]")


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=False)


def changed_files(base: str | None) -> list[str]:
    """Added or modified paths since the merge base; exits 2 when git cannot tell."""
    base = base or os.environ.get("GITHUB_BASE_REF") or "main"
    remote = f"origin/{base}"
    if _git("rev-parse", "--verify", "--quiet", f"{remote}^{{commit}}").returncode == 0:
        base = remote
    result = _git("diff", "-z", "--name-only", "--no-renames", "--diff-filter=AM", f"{base}...HEAD")
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        sys.exit(2)
    return [p for p in result.stdout.split("\0") if p]


def scan_file(path: Path) -> list[tuple[int, str]]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []
    return [
        (n, f"U+{ord(m.group()):04X}")
        for n, line in enumerate(text.split("\n"), start=1)
        if (m := FORBIDDEN.search(line))
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", metavar="REF", help="default: $GITHUB_BASE_REF, else main")
    ap.add_argument("files", nargs="*", metavar="FILE")
    args = ap.parse_args(argv)
    files = args.files or changed_files(args.base)
    if not files:
        print("No changed files versus base - nothing to scan.")
        return 0
    paths = [p for p in files if (REPO / p).is_file()]
    if not paths:
        print(f"None of the {len(files)} named file(s) exist - refusing to pass vacuously.")
        return 1
    bad = [f"  {p}:{n} [{what}]" for p in paths for n, what in scan_file(REPO / p)]
    print(f"Scanned {len(paths)} file(s), {len(bad)} emoji or em-dash line(s).", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
