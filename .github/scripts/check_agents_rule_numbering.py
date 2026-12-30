#!/usr/bin/env python3
"""Fails on an NNN- prefix, a non-root repo-wide, or a rule above the AGENTS.d/ that covers it."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agents_rule_meta as meta  # noqa: E402
import gen_agents_md as gen  # noqa: E402


def _inside(path: str, root: str) -> bool:
    return root == "." or path.startswith(root + "/")


def problems(rel: str, f: Path, roots: list[str]) -> list[str]:
    out = []
    if re.match(r"\d{3}-", f.name):
        out.append("has an NNN- prefix; a rule is its bare slug")
    if meta.parse_frontmatter(f).get("applies_to") == meta.REPO_WIDE and rel != ".":
        out.append(f"`applies_to: {meta.REPO_WIDE}` is only allowed in the root AGENTS.d/")
    globs = meta.applies_to(f)
    deeper = [
        r for r in roots if r != rel and _inside(r, rel) and all(_inside(g, r) for g in globs)
    ]
    if globs and deeper:
        out.append(f"must move to {max(deeper, key=len)}/AGENTS.d/: all its paths live there")
    return out


def main() -> int:
    roots = gen.discover_roots()
    all_roots = sorted(set(roots) | set(meta.HEADER_ROOTS))
    rules = [
        (rel, f)
        for rel in roots
        for f in sorted((gen.REPO / rel / "AGENTS.d").glob("*.md"))
        if f.name != meta.HEADER
    ]
    if not rules:
        print("check_agents_rule_numbering: no rule files matched - refusing to pass vacuously")
        return 1
    bad = [
        f"  FAIL {f.relative_to(gen.REPO).as_posix()} {why}"
        for rel, f in rules
        for why in problems(rel, f, all_roots)
    ]
    print(f"check_agents_rule_numbering: scanned {len(rules)} rule file(s)", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
