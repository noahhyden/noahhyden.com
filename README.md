<!-- noah:dir-readme v1 verified_as_of=2026-12-30 owner=@noahhyden -->

# noahhyden.com

The source of [noahhyden.com](https://noahhyden.com) and the monorepo for Noah Hyden's personal projects.

## 1. What is here

<!-- BEGIN GENERATED:inventory -->
The repository has **7** immediate subdirectories and **5** tracked files of its own.

| Subdirectory | Own README | Purpose |
|---|---|---|
| `.github/` | exempt | - |
| `AGENTS.d/` | exempt | - |
| `apps/` | yes | Things with a URL, one directory each |
| `docs/` | yes | Written records and repository standards |
| `experiments/` | yes | Work kept as a record, with no users and no releases |
| `packages/` | yes | Libraries that more than one thing imports, or that are published |
| `tools/` | yes | Programs a person installs and runs on their own machine, one directory each |

- `.gitignore`
- `.pre-commit-config.yaml`
- `CLAUDE.md`
- `Makefile`
- `pyproject.toml`
<!-- END GENERATED:inventory -->

**What belongs here.** The tree is organised by kind of thing:

| Directory | For |
|---|---|
| apps | Things with a URL, such as the site in `apps/site/` |
| packages | Libraries that more than one thing imports, or that are published |
| tools | Programs a person installs and runs on their own machine |
| experiments | Work kept as a record, with no users and no releases |
| docs | The written record: standards and decisions |

A directory of a given type appears only once something lives in it.

## Build the site

```sh
cd apps/site
npm ci
npm run build
```

The output is written to apps/site/dist. Details are in [`apps/site/README.md`](apps/site/README.md).

## 2. Why this exists

One repository holds the site and the projects, so they share one set of conventions, checks and CI.

<!-- BEGIN GENERATED:provenance -->
The repository first appears **at this path** on **2026-06-22**, authored by **noahhyden**, in commit `ed43df8b9777`.

Derived from git history. This is the first time the path appeared, so a rename reads as new.
<!-- END GENERATED:provenance -->

## 3. Decisions

<!-- BEGIN GENERATED:decisions -->
| ADR | Decision | Status | Dated |
|---|---|---|---|
| [000](/docs/architecture/adr/ADR-000-one-monorepo.md) | One monorepo for the personal projects | Accepted | 2026-12-30 |
<!-- END GENERATED:decisions -->

## Backlinks

<!-- BEGIN GENERATED:backlinks -->
- Up: this is the repository root.
- Down: [`apps/`](/apps/README.md), [`docs/`](/docs/README.md), [`experiments/`](/experiments/README.md), [`packages/`](/packages/README.md), [`tools/`](/tools/README.md)
- Standard this file follows: [`docs/directory-readme-standard.md`](/docs/directory-readme-standard.md)
<!-- END GENERATED:backlinks -->
