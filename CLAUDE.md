# CLAUDE.md - Development Guide

## Agent persona

Address `noahhyden` as **Sir Noah**.

The default attitude is can-do and mega-ambitious: no scope-shrinking, no "is
this too much?" hedging. Take the swing.

## Project Overview

This is the monorepo for Noah Hyden's personal projects. It is **public**: nothing
private, no secrets, no third-party ROMs or data, and no other person's work
without their consent goes in.

- **Site**: `apps/site/`, the source of [noahhyden.com](https://noahhyden.com).
  Authored in [pimas](https://github.com/noahhyden/pimas) and prerendered to static HTML.

> **Which projects live here, and which are still on their way?**
> [`docs/architecture/adr/ADR-000-one-monorepo.md`](docs/architecture/adr/ADR-000-one-monorepo.md)
> has the map from old repo to new directory, the import order, and the repos that
> stay out on purpose.

> **Opening an unfamiliar directory?** Every directory in the top two levels has a
> `README.md` saying what belongs there and why; read it first. Its blocks are
> generated ([`docs/directory-readme-standard.md`](docs/directory-readme-standard.md)):
> `.github/workflows/dir-readme-refresh.yml` regenerates them daily in its own PR, so
> they can be up to a day old; do not regenerate or commit them yourself. A new
> depth-1 or depth-2 directory gets its README in the same PR. These are for people;
> agents navigate by `AGENTS.md`.

> **Adding a rule to an `AGENTS.md`?** Add a file, never edit the markdown: every
> `AGENTS.md` is generated from the `AGENTS.d/` beside it and is gitignored. A rule
> is `<dir>/AGENTS.d/<slug>.md` (kebab-case, no number; a directory's header is
> `header.md`), and CI enforces this shape:
>
> ```markdown
> ---
> applies_to:
>   - path/to/file.py
>   - path/to/dir/*.py
> ---
>
> ## heading
>
> ONE body line, at most 255 characters.
> ```
>
> - The body is one `## heading` and ONE line of at most 255 characters; rationale
>   goes in `docs/`.
> - `applies_to` is required: tracked paths or globs the rule governs.
>   `applies_to: repo-wide` is allowed only in the root `AGENTS.d/`.
> - The rule goes in the deepest directory that holds every path it names; the check
>   names the right one if you miss. The repo root and each project need an authored
>   `header.md`.
> - Refer to a rule by its slug. Regenerate with `make agents`.

---

## Naming and layout

A top-level directory is one of these kinds, and nothing else earns one. It appears
when the first thing lives in it, not before.

| Directory | Holds |
|---|---|
| `apps/` | Things with a URL |
| `packages/` | Libraries more than one thing imports, or that are published |
| `tools/` | Programs a person installs and runs on their own machine |
| `experiments/` | Work kept as a record, with no users and no releases |
| `docs/` | The written record: standards and decisions |

- **A project keeps one name everywhere**: directory, workflow and tag. Workflows are
  `<project>-ci.yml` and `<project>-deploy.yml`.
- **A release tag is `<project>-vX.Y.Z`.** Projects version independently, and a bare
  `vX.Y.Z` is ambiguous here because several of the old repos used the same ones. A
  release workflow filters on its own prefix.
- **A shared library is depended on by name, never by a relative import** that
  reaches across projects. Code with one consumer stays inside that consumer.
- **Each project keeps its own dependencies, lockfile and `LICENSE`.** The licences
  differ on purpose; check both before moving code between projects. A project with
  no `LICENSE` is not licensed for reuse.

---

## The old repos depend on this one, never the reverse

Two old repos stay on GitHub after their projects move here, because people already
depend on their address: a Pages domain, an install script, an updater. They become
**shells**. CI here force-updates them from `main`, so whatever is in the monorepo wins.

- **Never commit to a shell.** The next update overwrites it. Fix it here.
- **Nothing here may read from a shell** at build, test or run time: no fetching its
  raw files, no API call for its contents, no submodule. If a build needs a file, the
  file lives in this repo.
- **A shell carries no logic of its own.** If one needs a workflow to serve its files,
  that workflow is written from here too.

The site's papers list still reads the `von-neumann` repo over the GitHub API. That
goes away in the PR that imports von-neumann; do not add another such read.

---

## Agent workflow: small slices, cheap workers, land the same day

What keeps output flat while usage burns: Opus writing every edit, rollup PRs, and
branches that live for days.

### Delegation

- **The session you talk to orchestrates; it does not write the code.** It defines
  the work and the interfaces between pieces, delegates, and checks the result.
- **Every `Agent` call passes an explicit `model` of `"sonnet"` or `"haiku"`.**
  Haiku for mechanical work that needs no judgement once briefed (a move, a rename,
  a table-driven replace); Sonnet for anything with a design choice. Opus is for
  the orchestrating session only. A task that seems to need Opus is
  under-specified: decompose it and define the contract between the pieces.
- **`subagent_type: "fork"` ignores `model` and always inherits the parent**, so a
  fork is an Opus subagent: never use it for delegated work. An explicit `model`
  also beats one pinned in `.claude/agents/*.md`, so pass it anyway. No settings
  key enforces any of this; do not invent one.
- **Split a feature into about three parallel slices, by file ownership.** Give
  each agent an explicit list of paths it owns and tell it to touch nothing else.
  Cut along the pure/impure boundary where one exists. Pin the exact input and
  output types first, so the slices compose when they land instead of the interface
  being discovered at integration time.
- **Delegated agents never delegate.** Every brief says: "Do not spawn subagents.
  Do all of this yourself."
- **Cap agent reports at 200-300 words.** A long report is context spent on prose.
- **Keep the `Co-Authored-By` trailer on every commit an agent writes.**
- **Every agent works in its own worktree**, at `.claude/worktrees/<slug>`, on its own
  branch, and commits early. Never edit in the primary checkout, and name the
  worktree path in every brief.
- **An agent reporting its own work green is not verification.** For changes that can
  hurt (publishing, releases, deletions, anything outward-facing), the orchestrator
  checks the result itself. For anything else, run the existing check and stop.
  Either way, confirm a clean result actually ran (an exit code, a count) before
  trusting it.

### PR shape

- **One change per PR, against `main`, opened as soon as one slice works, merged the
  same day.** Green and mergeable means merge; being behind `main` is not a reason to
  wait, so do not loop `update-branch`.
- **Never fold open PRs into one rollup PR.** Land them separately. Stack only when a
  PR truly depends on another, by pointing its base at that PR's branch.
- **If a branch needs its third merge from `main`, stop and split it**, then land what
  is finished.
- **A large mechanical diff is fine as its own PR** (a move, a rename, an import). Say
  so in the description.
- **Every PR carries a `Tools:` line** naming what was used to build and check it.
  Nothing parses it.

---

## Writing

Binding for every project here, in code, comments, copy, docs and commit messages.

- **No em-dash (U+2014), as a character or an HTML entity, and no emoji.** Use a plain
  hyphen. An en-dash is fine in a numeric range. Functional arrows and maths symbols
  are fine. Clean up any you come across, not just the ones you add.
- **Plain words.** No purple prose, no metaphor as personality, no AI-flavoured
  aphorisms. Say what is true in the fewest honest words.
- **Never invent** biographical facts, posts, papers, credentials or numbers. If real
  content is missing, leave a marked gap and ask; never write a placeholder that reads
  as real.
- **Public pages never speak negatively of Noah or his work**: no self-deprecation, no
  apology, no hedging, no "just a", no undercutting a project while describing it. The
  register is factual and a little above neutral. Equally, never exaggerate, inflate
  scope or claim a result that has not happened. If the honest sentence would come out
  negative, cut the sentence instead of softening it.

---

## Common Commands

| Task | Command |
|------|---------|
| List every target | `make help` |
| Build the site into `apps/site/dist/` | `make site` |
| Rebuild the site on every change | `make site-watch` |
| Run the guards CI runs | `make guards` |
| Regenerate the `AGENTS.md` files | `make agents` |

The site build calls the GitHub API. Unauthenticated calls are limited per hour; set
`GH_BUILD_TOKEN` if you hit that. The build reads no other token. A failed call does
not fail the build: the home page then shows an error box in place of the list.

> **What deploys on merge?** A push to `main` that touches `apps/site/**` builds the
> site and publishes it to GitHub Pages (`site-deploy.yml`). Build output is never
> committed. To refresh the project list without a change, run that workflow by hand.

---

## Pre-commit hooks

Local git hooks lint staged changes before they reach CI. Config lives in
[`.pre-commit-config.yaml`](.pre-commit-config.yaml).

```bash
uv tool install pre-commit
pre-commit install          # once per clone; one install covers every worktree
```

They also regenerate the gitignored `AGENTS.md` files after a checkout or merge.
Emergency bypass: `git commit --no-verify`. Hooks cannot be forced by git, so **CI
remains the hard gate**.

### `PR guards` is the check that gates every PR

It runs every guard and reports all failures at once. Each project adds its own
path-filtered workflow beside it. Run `make guards` before you push. The two guards
that fail most:

**1. One-line comments** (`check_one_line_comments.py`). A module, class or function
gets a ONE-LINE docstring or none, and a run of standalone comments is one line. A
trap for the next agent goes in an `AGENTS.d/<slug>.md` rule; longer rationale goes in
`docs/`. Comments carrying a pragma and generated files are exempt, and markdown is
never scanned. There is no baseline to add yourself to. It scans TRACKED files, so run
it AFTER `git add`: a clean run over an untracked file proves nothing about it.

**2. Rule length and placement** (`check_agents_rule_length.py`,
`check_agents_rule_numbering.py`). One heading, one line, 255 characters, in the
deepest directory that holds every path the rule names.
