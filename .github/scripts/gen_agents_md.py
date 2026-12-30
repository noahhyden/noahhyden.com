#!/usr/bin/env python3
"""Generates each AGENTS.md and AGENTS.index.json from the AGENTS.d/ directories (--write|--check)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agents_rule_meta as meta  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PRUNE_DIRS = {".git", ".claude", "node_modules", ".venv", "__pycache__", "dist", "build"}
BANNER = "<!-- GENERATED from AGENTS.d/ by .github/scripts/gen_agents_md.py - do not edit. -->"
PART_RE = re.compile(r"^[a-z0-9-]+\.md$")


def discover_roots() -> list[str]:
    """Every directory holding an AGENTS.d/, repo-relative, sorted."""
    roots = []
    for dirpath, dirnames, _ in os.walk(REPO):
        if "AGENTS.d" in dirnames:
            roots.append(Path(dirpath).relative_to(REPO).as_posix())
        dirnames[:] = [d for d in dirnames if d not in PRUNE_DIRS and d != "AGENTS.d"]
    return sorted(roots)


def parts(rel: str) -> list[Path]:
    """The parts of one root, header first; strays and a missing required header are fatal."""
    d = REPO / rel / "AGENTS.d"
    entries = (
        sorted(d.iterdir(), key=lambda p: (p.name != meta.HEADER, p.name)) if d.is_dir() else []
    )
    strays = [e.name for e in entries if not (e.is_file() and PART_RE.match(e.name))]
    if strays:
        raise SystemExit(f"{d}: not a valid part: {', '.join(strays)} (want <kebab-slug>.md)")
    if rel in meta.HEADER_ROOTS and not (d / meta.HEADER).is_file():
        raise SystemExit(f"{d}: missing {meta.HEADER}")
    return entries


def split_rule(path: Path) -> tuple[str, str]:
    """(heading line, rest of body) with the frontmatter removed."""
    body = meta.FRONTMATTER_RE.sub("", path.read_text(encoding="utf-8")).strip()
    heading, _, rest = body.partition("\n")
    return heading, rest.strip()


def render(rel: str, files: set[str], roots: list[str]) -> tuple[str, list[dict]]:
    """(AGENTS.md text, index entries for the scoped rules) of one root."""
    blocks, scoped = [], []
    entries = parts(rel)
    if not any(p.name == meta.HEADER for p in entries):
        blocks.append(f"# Agent rules for `{rel}/`")
    for p in entries:
        if p.name == meta.HEADER:
            blocks.append(p.read_text(encoding="utf-8").strip())
            continue
        heading, rest = split_rule(p)
        globs = meta.applies_to(p)
        if globs:
            part = p.relative_to(REPO).as_posix()
            for g in globs:
                if not meta.matches_tracked(g, files):
                    raise SystemExit(f"{part}: applies_to {g!r} matches no tracked file")
            listed = ", ".join(f"`{g}`" for g in globs)
            blocks.append(f"{heading}\n\nApplies to: {listed}.\n\n{rest}")
            scoped.append(
                {
                    "root": rel,
                    "file": part,
                    "heading": heading.lstrip("# "),
                    "applies_to": globs,
                    "summary": rest,
                }
            )
        else:
            blocks.append(f"{heading}\n\n{rest}")
    title, _, after = blocks[0].partition("\n")
    blocks[0] = f"{title}\n\n{BANNER}\n{after}".rstrip()
    nested = [r for r in roots if r != rel and rel == "."]
    if nested:
        links = "\n".join(f"- [`{r}/AGENTS.md`]({r}/AGENTS.md)" for r in nested)
        blocks.append(f"## Nested rule sets\n\n{links}")
    return "\n\n".join(blocks) + "\n", scoped


def generate() -> dict[Path, str]:
    """Every generated file and its wanted content."""
    roots = discover_roots()
    if not roots:
        raise SystemExit("gen_agents_md: no AGENTS.d/ found - refusing to pass vacuously")
    files = set(meta.tracked(REPO))
    out: dict[Path, str] = {}
    scoped: list[dict] = []
    for rel in roots:
        text, entries = render(rel, files, roots)
        out[REPO / rel / "AGENTS.md"] = text
        scoped += entries
    index = {"roots": roots, "scoped_rules": scoped}
    out[REPO / "AGENTS.index.json"] = json.dumps(index, indent=2) + "\n"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = ap.parse_args()
    stale = []
    for target, want in generate().items():
        if target.exists() and target.read_text(encoding="utf-8") == want:
            continue
        name = target.relative_to(REPO).as_posix()
        if args.write:
            target.write_text(want, encoding="utf-8")
            print(f"wrote {name}")
        else:
            stale.append(name)
    if stale:
        print(f"stale: {', '.join(stale)}. Run python3 .github/scripts/gen_agents_md.py --write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
