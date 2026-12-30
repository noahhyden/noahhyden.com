#!/usr/bin/env python3
"""A rule has applies_to, a heading and ONE body line of at most 255 chars."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agents_rule_meta as meta  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
RULE_RE = re.compile(r"(^|/)AGENTS\.d/[^/]+\.md$")
MAX_CHARS = 255


def rule_files() -> list[str]:
    return [
        f
        for f in meta.tracked(REPO)
        if RULE_RE.search(f) and not f.endswith(f"/{meta.HEADER}") and (REPO / f).is_file()
    ]


def problems(rel: str, files: set[str]) -> list[str]:
    path = REPO / rel
    body = meta.FRONTMATTER_RE.sub("", path.read_text(encoding="utf-8")).strip()
    heading, _, rest = body.partition("\n")
    lines = [ln for ln in rest.split("\n") if ln.strip()]
    out = []
    if not re.match(r"## \S", heading):
        out.append("no `## heading`")
    if len(lines) != 1 or len(lines[0]) > MAX_CHARS:
        longest = max(map(len, lines), default=0)
        out.append(f"{len(lines)} body line(s), longest {longest} chars")
    if not meta.parse_frontmatter(path).get("applies_to"):
        out.append(f"no applies_to (name the files, or `applies_to: {meta.REPO_WIDE}`)")
    for g in meta.applies_to(path):
        if not meta.matches_tracked(g, files):
            out.append(f"applies_to {g!r} matches no tracked file")
    return out


def main() -> int:
    paths = rule_files()
    if not paths:
        print("check_agents_rule_length: no rule files matched - refusing to pass vacuously")
        return 1
    files = set(meta.tracked(REPO))
    bad = [f"  FAIL {rel}: {why}" for rel in paths for why in problems(rel, files)]
    print(f"check_agents_rule_length: scanned {len(paths)} rule file(s)", *bad, sep="\n")
    if bad:
        print(
            f"A rule is one line of at most {MAX_CHARS} chars: keep the trap and its consequence."
        )
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
