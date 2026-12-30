# Directory README standard

Generator: [`.github/scripts/dir_readme.py`](/.github/scripts/dir_readme.py).
Configuration: [`docs/directory-readme.yml`](/docs/directory-readme.yml).

## Which directories

Every directory with tracked files, from the repository root down to depth 2, has a `README.md`.
Exemptions are listed in the configuration, each with a reason.

## Shape

- The first line is `<!-- noah:dir-readme v1 verified_as_of=YYYY-MM-DD owner=@handle -->`.
- The first paragraph says what the directory is. Parent READMEs quote it.
- Sections: what is here (and what belongs here), why it exists, decisions, backlinks.
- At most 200 lines.

## Generated blocks

Four blocks sit between `BEGIN GENERATED` and `END GENERATED` markers: inventory, provenance,
decisions and backlinks. Do not edit, regenerate or commit them. A daily workflow,
`dir-readme-refresh.yml`, regenerates them and lands the change on `main` as one bot PR, so they
can be up to a day old. A new README is committed with its four marker pairs empty.

Provenance is recorded only for commits on `main`. Decisions are linked from
`docs/architecture/adr/`, not restated; an ADR names its directories in its `Affects` line.

## Authored prose

State facts that can be checked. If no reason for a directory is on record, say so.
A backticked path must exist. Move `verified_as_of` forward only after re-reading the prose.

## Commands

```sh
# Scaffold a missing README
uv run --no-project --with pyyaml python .github/scripts/dir_readme.py generate --write --init <dir>
# Check what an author is responsible for (not block freshness)
uv run --no-project --with pyyaml python .github/scripts/dir_readme.py check
```
