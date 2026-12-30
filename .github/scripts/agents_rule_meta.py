"""Frontmatter reader for AGENTS.d rules, shared by the generator and the rule guards."""

from __future__ import annotations

import fnmatch
import re
import subprocess
from pathlib import Path

REPO_WIDE = "repo-wide"
HEADER = "header.md"
HEADER_ROOTS = (".", "apps/site")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):\s*(.*)$")
_ITEM_RE = re.compile(r"^\s+-\s*(.*?)\s*$")


def _unquote(s: str) -> str:
    return s[1:-1] if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'" else s


def parse_frontmatter(path: Path) -> dict:
    """Frontmatter as {key: str | list[str]}; {} when the file has none (a YAML subset)."""
    m = FRONTMATTER_RE.match(path.read_text(encoding="utf-8"))
    if not m:
        return {}
    out: dict = {}
    key = None
    for line in m.group(1).split("\n"):
        item = _ITEM_RE.match(line)
        if item and key is not None:
            if not isinstance(out[key], list):
                out[key] = []
            out[key].append(_unquote(item.group(1)))
            continue
        kv = _KEY_RE.match(line)
        if kv:
            key = kv.group(1)
            out[key] = _unquote(kv.group(2).strip())
    return out


def applies_to(path: Path) -> list[str]:
    """The paths/globs a rule names; [] when absent or marked `repo-wide`."""
    v = parse_frontmatter(path).get("applies_to", [])
    if isinstance(v, str):
        return [] if v in ("", REPO_WIDE) else [v]
    return [x for x in v if x]


def tracked(repo: Path) -> list[str]:
    """Every git-tracked path; raises when git fails so no guard passes on an empty list."""
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, check=True
    )
    return [p for p in out.stdout.split("\0") if p]


def matches_tracked(glob: str, files) -> bool:
    """True when `glob` is a tracked path or fnmatches one; literal first because of `[x]` paths."""
    return glob in files or any(fnmatch.fnmatch(f, glob) for f in files)
