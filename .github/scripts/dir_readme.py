#!/usr/bin/env python3
"""Generates and checks the per-directory README.md files; rules in docs/directory-readme-standard.md."""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
CONFIG = "docs/directory-readme.yml"
ADR_DIR = "docs/architecture/adr"
STANDARD = "docs/directory-readme-standard.md"
REPO_URL = "https://github.com/noahhyden/noahhyden.com"
TRUNK_REFS = ("origin/main", "main")
BLOCKS = ("inventory", "provenance", "decisions", "backlinks")
ROOT = "."
PURPOSE_MAX = 140
FILE_LIST_CAP = 30

MARKER_RE = re.compile(
    r"<!--\s*noah:dir-readme\s+v1\s+verified_as_of=(\d{4}-\d{2}-\d{2})\s+owner=@[A-Za-z0-9-]+\s*-->"
)
# A backticked token is a repository path only with a slash and no whitespace or shell punctuation.
PATHISH_RE = re.compile(r"`([A-Za-z0-9_.][A-Za-z0-9_./-]*/[A-Za-z0-9_./*-]*)`")
PENDING_PROVENANCE = (
    "Not recorded here. Provenance is filled in from git history once this directory is on `main`."
)

SKELETON = """\
<!-- noah:dir-readme v1 verified_as_of={today} owner=@noahhyden -->

# `{rel}/`

TODO: one sentence saying what this directory is.

## 1. What is here

<!-- BEGIN GENERATED:inventory -->
<!-- END GENERATED:inventory -->

**What belongs here.** TODO.

## 2. Why this exists

No recorded rationale.

<!-- BEGIN GENERATED:provenance -->
<!-- END GENERATED:provenance -->

## 3. Decisions

<!-- BEGIN GENERATED:decisions -->
<!-- END GENERATED:decisions -->

## Backlinks

<!-- BEGIN GENERATED:backlinks -->
<!-- END GENERATED:backlinks -->
"""


class Refusal(RuntimeError):
    """The repository cannot be read well enough to answer; never turned into success."""


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if check and res.returncode:
        raise Refusal(f"git {' '.join(args)} exited {res.returncode}: {res.stderr.strip()}")
    return res


def tracked_files() -> list[str]:
    files = [f for f in git("ls-files", "-z").stdout.split("\0") if f]
    if not files:
        raise Refusal("git ls-files returned nothing; refusing to work on a tree of zero files")
    return files


def trunk_ref() -> str:
    """The ref provenance is judged against; refuses on a shallow clone or with no main."""
    if git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        raise Refusal("git history is shallow; fetch all of it (fetch-depth: 0)")
    for ref in TRUNK_REFS:
        if not git("rev-parse", "--verify", "--quiet", ref, check=False).returncode:
            return ref
    raise Refusal(f"none of {', '.join(TRUNK_REFS)} resolves")


def load_config() -> dict:
    """The config, with each exemption list turned into {path or name: reason}."""
    cfg = yaml.safe_load((REPO / CONFIG).read_text(encoding="utf-8"))
    for section, key in (("exclude", "path"), ("exclude_names", "name")):
        entries = cfg.get(section) or []
        if any(not str(e.get("reason") or "").strip() or not e.get(key) for e in entries):
            raise Refusal(f"{CONFIG}: every `{section}` entry needs `{key}` and `reason`")
        cfg[section] = {e[key]: e["reason"] for e in entries}
    return cfg


def all_dirs(files: list[str]) -> set[str]:
    return {ROOT} | {str(p) for f in files for p in Path(f).parents}


def depth_of(rel: str) -> int:
    return 0 if rel == ROOT else rel.count("/") + 1


def parent_of(rel: str) -> str:
    return str(Path(rel).parent)


def readme_of(rel: str) -> str:
    return "README.md" if rel == ROOT else f"{rel}/README.md"


def exempt(rel: str, cfg: dict) -> bool:
    """An excluded path covers its subtree; an excluded name covers every directory so named."""
    under = any(rel == p or rel.startswith(p + "/") for p in cfg["exclude"])
    return under or any(part in cfg["exclude_names"] for part in rel.split("/"))


def by_depth(dirs) -> list[str]:
    return sorted(dirs, key=lambda r: (depth_of(r), r))


def required_dirs(cfg: dict, files: list[str]) -> list[str]:
    return by_depth(
        d for d in all_dirs(files) if depth_of(d) <= cfg["depth"] and not exempt(d, cfg)
    )


def children_of(rel: str, files: list[str]) -> list[str]:
    return sorted(d for d in all_dirs(files) if d != ROOT and parent_of(d) == rel)


def load_adrs() -> list[dict]:
    adrs = []
    for p in sorted((REPO / ADR_DIR).glob("ADR-*.md")):
        text = p.read_text(encoding="utf-8")
        title = re.search(r"^#\s*ADR-(\d+):\s*(.+)$", text, re.M)
        if not title:
            continue
        head = dict(re.findall(r"^-?\s*\*\*(\w+):\*\*[ \t]*(.+)$", text, re.M))
        adrs.append(
            {
                "num": title[1],
                "title": title[2].strip(),
                "status": head.get("Status", "unknown").strip(),
                "date": head.get("Date", "unknown").strip(),
                "affects": [a.strip(" `").rstrip("/") for a in head.get("Affects", "").split(",")],
                "path": f"{ADR_DIR}/{p.name}",
            }
        )
    return adrs


def governs(adr: dict, rel: str) -> bool:
    """An ADR names this directory, something inside it, or a directory above it (`.` is root only)."""
    return any(
        a == rel
        or (a and ROOT not in (a, rel) and (a.startswith(rel + "/") or rel.startswith(a + "/")))
        for a in adr["affects"]
    )


def block_re(name: str) -> re.Pattern[str]:
    return re.compile(
        rf"(<!-- BEGIN GENERATED:{name} -->)(.*?)(<!-- END GENERATED:{name} -->)", re.S
    )


def strip_generated(text: str) -> str:
    for name in BLOCKS:
        text = block_re(name).sub("", text)
    return MARKER_RE.sub("", text)


def block_errors(text: str, loc: str) -> list[str]:
    """Each block exactly once, so no second copy can sit there stale."""
    return [
        f"{loc}: needs exactly one `{name}` generated block"
        for name in BLOCKS
        if len(block_re(name).findall(text)) != 1 or text.count(f"GENERATED:{name} -->") != 2
    ]


def purpose_of(text: str) -> str:
    """The first paragraph of a README's prose, cut to one sentence when it is long."""
    para: list[str] = []
    for line in strip_generated(text).splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "<!--", ">", "|", "-", "*", "`")):
            para.append(line)
        elif para:
            break
    out = " ".join(para)
    if len(out) > PURPOSE_MAX:
        out = re.split(r"\.\s", out)[0]
    if len(out) > PURPOSE_MAX:
        out = out[:PURPOSE_MAX].rsplit(" ", 1)[0] + "..."
    return out.rstrip(".").replace("|", "\\|")


def render_inventory(rel: str, cfg: dict, files: list[str]) -> str:
    kids = children_of(rel, files)
    own = sorted(Path(f).name for f in files if parent_of(f) == rel and Path(f).name != "README.md")
    name = "The repository" if rel == ROOT else f"`{rel}/`"
    lines = [
        f"{name} has **{len(kids)}** immediate {'subdirectory' if len(kids) == 1 else 'subdirectories'}"
        f" and **{len(own)}** tracked {'file' if len(own) == 1 else 'files'} of its own."
    ]
    if kids:
        lines += ["", "| Subdirectory | Own README | Purpose |", "|---|---|---|"]
        for k in kids:
            readme = REPO / k / "README.md"
            text = readme.read_text(encoding="utf-8") if readme.exists() else ""
            has = "yes" if text else "exempt" if exempt(k, cfg) else "not yet"
            lines.append(f"| `{Path(k).name}/` | {has} | {purpose_of(text) or '-'} |")
    if own:
        lines += [""] + [f"- `{f}`" for f in own[:FILE_LIST_CAP]]
        if len(own) > FILE_LIST_CAP:
            lines.append(f"- _(+{len(own) - FILE_LIST_CAP} more, not shown)_")
    return "\n".join(lines)


def render_provenance(rel: str, trunk: str) -> str:
    log = git(
        "log",
        "--diff-filter=A",
        "--reverse",
        "--date=short",
        "--abbrev=12",
        "--format=%H%x1f%h%x1f%ad%x1f%an%x1f%s",
        "--",
        rel,
    ).stdout.splitlines()
    if not log:
        return PENDING_PROVENANCE
    full, short, date, author, subject = log[0].split("\x1f", 4)
    # A squash or rebase merge rewrites a branch commit, so only a commit on main is recorded.
    if git("merge-base", "--is-ancestor", full, trunk, check=False).returncode:
        return PENDING_PROVENANCE
    pr = re.search(r"\(#(\d+)\)\s*$", subject)
    where = f"[#{pr[1]}]({REPO_URL}/pull/{pr[1]})" if pr else f"commit `{short}`"
    name = "The repository" if rel == ROOT else f"`{rel}/`"
    return (
        f"{name} first appears **at this path** on **{date}**, authored by **{author}**, in {where}.\n\n"
        "Derived from git history. This is the first time the path appeared, so a rename reads as new."
    )


def render_decisions(rel: str, adrs: list[dict]) -> str:
    rows = [
        f"| [{a['num']}](/{a['path']}) | {a['title']} | {a['status']} | {a['date']} |"
        for a in adrs
        if governs(a, rel)
    ]
    if not rows:
        return f"No ADR names this directory in its `Affects` line. The log is [`{ADR_DIR}/`](/{ADR_DIR}/)."
    return "\n".join(["| ADR | Decision | Status | Dated |", "|---|---|---|---|", *rows])


def render_backlinks(rel: str, files: list[str]) -> str:
    if rel == ROOT:
        lines = ["- Up: this is the repository root."]
    else:
        up = parent_of(rel)
        label = "repository root" if up == ROOT else f"`{up}/`"
        lines = [f"- Up: [{label}](/{readme_of(up)})"]
    kids = [k for k in children_of(rel, files) if (REPO / k / "README.md").exists()]
    if kids:
        lines.append("- Down: " + ", ".join(f"[`{Path(k).name}/`](/{k}/README.md)" for k in kids))
    lines.append(f"- Standard this file follows: [`{STANDARD}`](/{STANDARD})")
    return "\n".join(lines)


def splice(text: str, rel: str, cfg: dict, files: list[str], trunk: str) -> str:
    adrs = load_adrs()
    rendered = {
        "inventory": render_inventory(rel, cfg, files),
        "provenance": render_provenance(rel, trunk),
        "decisions": render_decisions(rel, adrs),
        "backlinks": render_backlinks(rel, files),
    }
    for name, body in rendered.items():
        text = block_re(name).sub(lambda m, b=body: f"{m[1]}\n{b}\n{m[3]}", text)
    return text


def cmd_generate(args: argparse.Namespace) -> int:
    cfg, trunk, files = load_config(), trunk_ref(), tracked_files()
    targets = [str(Path(p)) for p in args.paths] or required_dirs(cfg, files)
    changed, failures = 0, []
    for rel in targets:
        path = REPO / readme_of(rel)
        if not path.exists():
            if not args.init:
                failures.append(f"{readme_of(rel)} does not exist; pass --init to scaffold it")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(SKELETON.format(today=dt.date.today(), rel=rel), encoding="utf-8")
        text = path.read_text(encoding="utf-8")
        errors = block_errors(text, readme_of(rel))
        if errors:
            failures += errors
            continue
        new = splice(text, rel, cfg, files, trunk)
        if new != text:
            changed += 1
            if args.write:
                path.write_text(new, encoding="utf-8")
            print(f"dir_readme: {readme_of(rel)} {'rewritten' if args.write else 'is out of date'}")
    print(
        f"dir_readme: {changed} file(s) {'rewritten' if args.write else 'out of date'} of {len(targets)}"
    )
    for failure in failures:
        print(f"  - {failure}", file=sys.stderr)
    return 1 if failures or (changed and not args.write) else 0


def check_all(cfg: dict, files: list[str], today: dt.date) -> list[str]:
    """What an author can fix; block freshness belongs to the daily refresh, not to this."""
    dirs = all_dirs(files)
    names = {Path(d).name for d in dirs}
    errors = [
        f"{CONFIG}: excludes `{p}`, which holds no tracked files"
        for p in cfg["exclude"]
        if p not in dirs
    ]
    errors += [
        f"{CONFIG}: no directory is named `{n}`" for n in cfg["exclude_names"] if n not in names
    ]
    for adr in load_adrs():
        if adr["affects"] == [""]:
            errors.append(f"{adr['path']}: no `- **Affects:**` line (use `.` for repo-wide)")
        errors += [
            f"{adr['path']}: affects `{a}`, which holds no tracked files"
            for a in adr["affects"]
            if a and a not in dirs and a not in files
        ]
    for rel in required_dirs(cfg, files):
        loc = readme_of(rel)
        if not (REPO / loc).exists():
            errors.append(f"{loc} is missing; scaffold it with `generate --write --init {rel}`")
            continue
        text = (REPO / loc).read_text(encoding="utf-8")
        errors += block_errors(text, loc)
        marker = MARKER_RE.match(text)
        if not marker:
            errors.append(f"{loc}: first line is not a `noah:dir-readme v1` marker")
        else:
            age = (today - dt.date.fromisoformat(marker[1])).days
            if not 0 <= age <= cfg["review_after_days"]:
                errors.append(
                    f"{loc}: verified_as_of is {age} days old; re-read the prose, then update it"
                )
        if len(text.splitlines()) > cfg["max_lines"]:
            errors.append(f"{loc}: over {cfg['max_lines']} lines")
        for cited in PATHISH_RE.findall(strip_generated(text)):
            if cited in cfg.get("allow_unresolved_paths", []) or "*" in cited:
                continue
            if not (REPO / rel / cited).exists() and not (REPO / cited).exists():
                errors.append(f"{loc}: cites `{cited}`, which does not exist")
    return errors


def cmd_check(_: argparse.Namespace) -> int:
    cfg, files = load_config(), tracked_files()
    errors = check_all(cfg, files, dt.date.today())
    if not errors:
        print(f"[dir-readme] OK: {len(required_dirs(cfg, files))} READMEs checked.")
        return 0
    print(f"[dir-readme] {len(errors)} problem(s). The standard is {STANDARD}.")
    for e in errors:
        print(f"  - {e}")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="re-derive the generated blocks")
    g.add_argument("paths", nargs="*", help="directories (default: all required)")
    g.add_argument("--write", action="store_true")
    g.add_argument("--init", action="store_true", help="scaffold a missing README")
    g.set_defaults(func=cmd_generate)
    sub.add_parser("check", help="fail on a missing or unsound README").set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Refusal as exc:
        print(f"dir_readme: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
