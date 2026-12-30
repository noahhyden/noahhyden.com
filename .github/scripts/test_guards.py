"""Tests for the AGENTS.d generator and the repo guards."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_agents_rule_length as length  # noqa: E402
import check_agents_rule_numbering as numbering  # noqa: E402
import check_no_emoji_emdash as emoji  # noqa: E402
import check_one_line_comments as comments  # noqa: E402
import gen_agents_md as gen  # noqa: E402

DASH = "\u2014"


def git(repo: Path, *args: str) -> None:
    ident = [
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "commit.gpgsign=false",
    ]
    subprocess.run(["git", *ident, *args], cwd=repo, check=True, capture_output=True)


def write(repo: Path, rel: str, text: str) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8")
    git(repo, "add", rel)


def rule(glob: str, body: str = "Body.") -> str:
    scope = f"applies_to:\n  - {glob}" if glob != "repo-wide" else "applies_to: repo-wide"
    return f"---\n{scope}\n---\n## Title\n\n{body}\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q", "-b", "main")
    for mod in (gen, length, comments, emoji):
        monkeypatch.setattr(mod, "REPO", tmp_path)
    return tmp_path


@pytest.fixture
def tree(repo):
    write(repo, "AGENTS.d/header.md", "# Root\n")
    write(repo, "apps/site/AGENTS.d/header.md", "# Site\n")
    write(repo, "apps/site/a.ts", "export {}\n")
    write(repo, "AGENTS.d/wide.md", rule("repo-wide"))
    write(repo, "apps/site/AGENTS.d/local.md", rule("apps/site/*.ts"))
    return repo


def test_generate_renders_rules_links_and_index(tree):
    out = gen.generate()
    assert "## Title\n\nBody." in out[tree / "AGENTS.md"]
    assert "(apps/site/AGENTS.md)" in out[tree / "AGENTS.md"]
    assert "Applies to: `apps/site/*.ts`." in out[tree / "apps/site/AGENTS.md"]
    assert "local.md" in out[tree / "AGENTS.index.json"]


@pytest.mark.parametrize(
    "rel,text", [("AGENTS.d/x.md", rule("gone.py")), ("AGENTS.d/sub/x.md", rule("repo-wide"))]
)
def test_generate_rejects_dead_scope_and_strays(tree, rel, text):
    write(tree, rel, text)
    with pytest.raises(SystemExit):
        gen.generate()


def test_generate_requires_headers_and_roots(repo):
    with pytest.raises(SystemExit, match="vacuously"):
        gen.generate()
    write(repo, "AGENTS.d/wide.md", rule("repo-wide"))
    with pytest.raises(SystemExit, match="missing header.md"):
        gen.generate()


def test_rule_guards_pass_a_good_tree(tree):
    assert length.main() == 0
    assert numbering.main() == 0


@pytest.mark.parametrize(
    "text", [rule("repo-wide", "x" * 256), rule("repo-wide", "a\nb"), "## T\n\nb\n", rule("no.py")]
)
def test_length_guard_rejects(tree, text):
    write(tree, "AGENTS.d/bad.md", text)
    assert length.main() == 1


@pytest.mark.parametrize(
    "rel,text",
    [
        ("AGENTS.d/001-a.md", rule("repo-wide")),
        ("AGENTS.d/above.md", rule("apps/site/a.ts")),
        ("apps/site/AGENTS.d/wide.md", rule("repo-wide")),
    ],
)
def test_numbering_guard_rejects(tree, rel, text):
    write(tree, rel, text)
    assert numbering.main() == 1


def test_guards_fail_on_nothing_and_on_git_failure(repo, monkeypatch, tmp_path_factory):
    assert (length.main(), numbering.main(), comments.main()) == (1, 1, 1)
    monkeypatch.setenv("GIT_DIR", str(tmp_path_factory.mktemp("x") / "none"))
    with pytest.raises(subprocess.CalledProcessError):
        comments.main()


@pytest.mark.parametrize(
    "path,text",
    [
        ("a.py", '"""one\ntwo"""\n'),
        ("a.py", "# a\n# b\n"),
        ("a.py", "def (\n"),
        ("a.mjs", "// a\n// b\n"),
        ("a.js", "/*\n a\n*/\n"),
        ("a.tsx", "  {/* a */}\n  {/* b */}\n"),
        ("a.tsx", "  {/* a\n b */}\n"),
        ("a.sh", "#!/bin/sh\n# a\n# b\n"),
        ("a.yml", "# a\n# b\n"),
        ("a.toml", 'k = """x"""\n# a\n# b\n'),
    ],
)
def test_comment_runs_fail(path, text):
    assert comments.violations(path, text)


@pytest.mark.parametrize(
    "path,text",
    [
        ("a.py", '"""one."""\nx = 1  # a\ny = 2  # b\n'),
        ("a.ts", "// eslint-disable-next-line\n// why\n"),
        ("a.ts", "// DO NOT EDIT\n// a\n// b\n"),
        ("a.tsx", 'const s = "{/*"\n'),
        ("a.sh", "#!/bin/sh\n# a\ncat <<EOF\n# x\n# y\nEOF\n"),
        ("a.yml", "run: |\n  # a\n  # b\n"),
        ("a.toml", 'k = """\n# a\n# b\n"""\n'),
    ],
)
def test_comment_shapes_pass(path, text):
    assert comments.violations(path, text) == []


def test_emoji_explicit_files(repo):
    write(repo, "ok.md", "a - b\n")
    write(repo, "bad.md", f"a {DASH} b\n")
    write(repo, "emoji.md", "\U0001f600\n")
    assert emoji.main(["ok.md"]) == 0
    assert emoji.main(["bad.md"]) == 1
    assert emoji.main(["emoji.md"]) == 1
    assert emoji.main(["gone.md"]) == 1


def test_emoji_diff_includes_renames_and_fails_without_a_base(repo, monkeypatch):
    monkeypatch.delenv("GITHUB_BASE_REF", raising=False)
    write(repo, "old.md", f"{DASH}\n")
    git(repo, "commit", "-qm", "a")
    git(repo, "checkout", "-qb", "topic")
    git(repo, "mv", "old.md", "new.md")
    git(repo, "commit", "-qm", "b")
    assert emoji.main([]) == 1
    with pytest.raises(SystemExit) as err:
        emoji.main(["--base", "nope"])
    assert err.value.code == 2
