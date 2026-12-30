<!-- noah:dir-readme v1 verified_as_of=2026-12-30 owner=@noahhyden -->

# noahhyden.com

The source of [noahhyden.com](https://noahhyden.com) and the monorepo for Noah Hyden's personal projects.

## 1. What is here

<!-- BEGIN GENERATED:inventory -->
<!-- END GENERATED:inventory -->

**What belongs here.** The tree is organised by kind of thing:

| Directory | For |
|---|---|
| apps | Things that are deployed or run, such as the site in `apps/site/` |
| packages | Libraries that other code imports |
| tools | Developer tools |
| experiments | Trials and research that nothing else depends on |
| docs | Written records and repository standards |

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
<!-- END GENERATED:provenance -->

## 3. Decisions

<!-- BEGIN GENERATED:decisions -->
<!-- END GENERATED:decisions -->

## Backlinks

<!-- BEGIN GENERATED:backlinks -->
<!-- END GENERATED:backlinks -->
