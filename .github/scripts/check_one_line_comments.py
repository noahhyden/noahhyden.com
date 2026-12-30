#!/usr/bin/env python3
"""Explanation in code is capped at ONE line, enforced at zero over every tracked source file."""

from __future__ import annotations

import ast
import io
import re
import sys
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agents_rule_meta as meta  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
JS_EXT = (".ts", ".tsx", ".mjs", ".js")
HASH_EXT = (".sh", ".yml", ".yaml", ".toml")
PRAGMAS = (
    "noqa",
    "type: ignore",
    "pragma:",
    "ruff:",
    "mypy:",
    "nosec",
    "pylint:",
    "fmt:",
    "eslint-disable",
    "eslint-enable",
    "@vitest-environment",
    "@ts-expect-error",
    "@ts-ignore",
    "@ts-nocheck",
    "prettier-ignore",
    "oxlint-disable",
    "biome-ignore",
    "/// <reference",
    "istanbul ignore",
    "c8 ignore",
    "shellcheck",
    "DO NOT EDIT",
    "AUTO-GENERATED",
    "SPDX-",
    "Copyright",
    "!/usr/bin",
    "-*- coding",
)
GENERATED_RE = re.compile(
    r"^\s*(#|//|/\*|\*).*(DO NOT EDIT|AUTO-?GENERATED|THIS FILE IS GENERATED|@generated)",
    re.I | re.M,
)
YAML_BLOCK_RE = re.compile(r"^(\s*)\S.*:\s*[|>][+\-0-9]*\s*(#.*)?$")
HEREDOC_RE = re.compile(r"(?<!<)<<-?\s*[\"']?([A-Za-z_]\w*)")


def _pragma(block: list[str]) -> bool:
    return any(p in line for line in block for p in PRAGMAS)


def _runs(linenos: list[int], lines: list[str]) -> list[tuple[int, int]]:
    """(first line, length) of each pragma-free run of consecutive comment lines longer than one."""
    groups: list[list[int]] = []
    for n in linenos:
        if groups and n == groups[-1][-1] + 1:
            groups[-1].append(n)
        else:
            groups.append([n])
    return [(g[0], len(g)) for g in groups if len(g) > 1 and not _pragma([lines[n - 1] for n in g])]


def python_violations(text: str) -> list[tuple[int, int]]:
    """Multi-line docstrings and standalone comment runs; an unparseable file is a violation."""
    lines = text.split("\n")
    try:
        tree = ast.parse(text)
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (SyntaxError, tokenize.TokenError):
        return [(1, 0)]
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if ast.get_docstring(node) is not None:
            doc = node.body[0]
            span = doc.end_lineno - doc.lineno + 1
            if span > 1:
                out.append((doc.lineno, span))
    standalone = [
        t.start[0]
        for t in toks
        if t.type == tokenize.COMMENT and not lines[t.start[0] - 1][: t.start[1]].strip()
    ]
    return out + _runs(standalone, lines)


def js_violations(text: str) -> list[tuple[int, int]]:
    """Multi-line block comments, `//` runs and own-line JSX `{/*` runs."""
    lines = text.split("\n")
    out: list[tuple[int, int]] = []
    slashes: list[int] = []
    jsx_lines: list[int] = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        jsx = s.startswith("{/*")
        if s.startswith("//"):
            slashes.append(i + 1)
        elif jsx and "*/" in s:
            jsx_lines.append(i + 1)
        elif (s.startswith("/*") or jsx) and "*/" not in s[2:]:
            j = i
            while j < len(lines) and "*/" not in lines[j]:
                j += 1
            block = lines[i : j + 1]
            if len(block) > 1 and not _pragma(block):
                out.append((i + 1, len(block)))
            i = j
        i += 1
    return out + _runs(slashes, lines) + _runs(jsx_lines, lines)


def hash_violations(text: str, path: str) -> list[tuple[int, int]]:
    """Standalone `#` runs, skipping YAML block scalars, shell heredocs and TOML triple quotes."""
    lines = text.split("\n")
    standalone: list[int] = []
    indent = None
    end = None
    quote = None
    for i, raw in enumerate(lines, start=1):
        s = raw.strip()
        if indent is not None:
            if not s or len(raw) - len(raw.lstrip(" ")) > indent:
                continue
            indent = None
        if end is not None:
            if s == end:
                end = None
            continue
        if quote is not None:
            if raw.count(quote) % 2:
                quote = None
            continue
        if s.startswith("#"):
            if not (i == 1 and s.startswith("#!")):
                standalone.append(i)
            continue
        if path.endswith((".yml", ".yaml")) and (m := YAML_BLOCK_RE.match(raw)):
            indent = len(m.group(1))
        elif path.endswith(".sh") and (m := HEREDOC_RE.search(raw)):
            end = m.group(1)
        elif path.endswith(".toml"):
            quote = next((q for q in ('"""', "'''") if raw.count(q) % 2), None)
    return _runs(standalone, lines)


def violations(path: str, text: str) -> list[tuple[int, int]]:
    if GENERATED_RE.search("\n".join(text.split("\n")[:40])):
        return []
    if path.endswith(".py"):
        return python_violations(text)
    if path.endswith(JS_EXT):
        return js_violations(text)
    return hash_violations(text, path)


def main() -> int:
    paths = [
        p
        for p in meta.tracked(REPO)
        if p.endswith((".py", *JS_EXT, *HASH_EXT)) and (REPO / p).is_file()
    ]
    if not paths:
        print("one-line-comments: no source files matched - refusing to pass vacuously")
        return 1
    bad = []
    for p in paths:
        for line, span in violations(p, (REPO / p).read_text(encoding="utf-8", errors="replace")):
            why = f"comment spans {span} lines" if span else "does not parse"
            bad.append(f"  FAIL {p}:{line}  {why}")
    print(
        f"one-line-comments: scanned {len(paths)} file(s), {len(bad)} violation(s)", *bad, sep="\n"
    )
    if bad:
        print("Explanation in code is ONE line; move the rest into an AGENTS.d rule or a doc.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
