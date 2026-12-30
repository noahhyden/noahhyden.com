# ADR-000: One monorepo for the personal projects

- **Status:** Accepted
- **Date:** 2026-12-30
- **Authors:** @noahhyden
- **Affects:** `.`

## Context

The personal projects lived in separate repositories. Each carried its own copy of
the same guard scripts and conventions, and the copies had drifted apart. Projects
that depend on each other could not change together.

## Decision

`noahhyden/noahhyden.com` holds them all. It follows the structure of
klarum-monorepo, without the parts that exist for a team: no staging branches, no CI
region map, no lint baselines, no land bot.

| Old repo | New home |
|---|---|
| `noahhyden.com` | `apps/site` |
| `proof-swarm` | `experiments/proof-swarm` |
| `erbina` | `tools/erbina` |
| `pimas` | `packages/pimas` |
| `ataegina-cli` | `tools/ataegina` |
| `von-neumann` | `apps/von-neumann` |

They are imported in that order, one PR each, with their history.

- **History is rewritten into the new path** (`git filter-repo
  --to-subdirectory-filter`), so `git log -- <new path>` works. Commit ids change as a
  result, so anything keyed on an old id needs a frozen record made before the import.
- **`von-neumann` and `ataegina-cli` stay on GitHub as shells.** The first serves
  vn.noahhyden.com, because GitHub Pages allows one site per repo. The second serves
  the address that installed copies of ataegina update from. CI here force-updates
  both. They depend on this repo; this repo never reads from them.
- **Both sites stay on `pimas-ui` 0.1.2** from npm. Version 0.2.0 removed the renderer
  they are built with, so `packages/pimas` is not linked into them.

Staying out: `homebrew-tap` and the `noahhyden` profile repo only work as separate
repos, and the private repos stay private because this one is public.

## Consequences

- One set of guards, rules and conventions, and one place to change them.
- Projects release independently, with tags of the form `<project>-vX.Y.Z`.
- Each project keeps its own licence, lockfile and dependencies.
- Publishing settings that name the old repos (npm trusted publishing, the MCP
  registry entry, the shells' deploy credentials) have to be changed by hand, one
  project at a time.
