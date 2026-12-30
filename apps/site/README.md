<!-- noah:dir-readme v1 verified_as_of=2026-12-30 owner=@noahhyden -->

# `apps/site/`

Source for [noahhyden.com](https://noahhyden.com), a personal site for Noah Hyden, prerendered to static HTML.

## 1. What is here

<!-- BEGIN GENERATED:inventory -->
`apps/site/` has **2** immediate subdirectories and **5** tracked files of its own.

| Subdirectory | Own README | Purpose |
|---|---|---|
| `AGENTS.d/` | exempt | - |
| `src/` | not yet | - |

- `.gitignore`
- `build.mjs`
- `package-lock.json`
- `package.json`
- `tsconfig.json`
<!-- END GENERATED:inventory -->

**What belongs here.** The site and everything only it uses. It is authored in [pimas](https://github.com/noahhyden/pimas) (a from-scratch reactive UI framework, published to npm as `pimas-ui`). The source of truth is `src/`. `build.mjs` renders it to `dist/`, and GitHub Actions uploads that to GitHub Pages. No build output is committed.

## Properties

- **Almost no JavaScript by default.** Pages are rendered to HTML in Node at build time by the string backend in pimas-ui/server. A page without an island ships only a small inline theme toggle.
- **Zero external requests at runtime.** Fonts are self-hosted (vendored from Fontsource, woff2 only), and GitHub data is fetched at build time, not in the browser. Nothing on a served page reaches a third-party origin.
- **Interactive islands ship JS only where used.** The few interactive components (`src/islands/`) are built as their own lazy-loaded client bundles; only a page that mounts an island loads them.

## Build

```sh
cd apps/site
npm ci
npm run build          # esbuild -> pimas-ui/server renderToString -> dist/*.html
```

`build.mjs` is the whole pipeline, with no Vite and no meta-framework. For each route it esbuilds the page's `.tsx` for Node (keeping `pimas-ui` external so there is exactly one reactive kernel instance), renders it to a string, wraps it in a `<head>` built from the page's `meta` export, and writes one `index.html` per route. It then builds the island client bundles, copies the self-hosted fonts, and emits `sitemap.xml`, `robots.txt`, `.nojekyll`, and `CNAME`.

## Routes

Routes are the `ROUTES` table in `build.mjs`; `sitemap.xml` falls out of it. Each route writes an `index.html` in its own directory, so it serves at a clean, extensionless URL.

| Route | Page source |
| --- | --- |
| `/` | `src/pages/index.tsx` (at build time: repositories from the GitHub API, papers from `apps/von-neumann/papers/`) |
| `/pimas/` | `src/pages/pimas.tsx` |
| `/von-neumann/` | `src/pages/von-neumann.tsx` |
| `/erbina/` | `src/pages/erbina.tsx` |
| `/ataegina/` | `src/pages/ataegina.tsx` |

## Layout

```
apps/site/
  build.mjs            the whole build (route loop, islands, fonts, sitemap)
  package.json         build/serve scripts; pimas-ui + fonts as deps
  src/
    design.ts          colour/type tokens, base CSS, theme script, <head> builder, metric sentinels; apps/von-neumann/frontend builds on it
    gh.ts              GitHub API request headers
    components/        Shell, Nav, Footer, Azulejo, icons
    pages/             one .tsx per route (export default + `export const meta`)
    islands/           interactive components shipped as lazy client bundles
```

Build output lands in `dist/` (gitignored).

## Deploy

Deploys are automatic. `.github/workflows/site-deploy.yml` builds the site on every push to `main` that touches `apps/site/` and uploads `dist/` to GitHub Pages with actions/deploy-pages; the Pages source is **GitHub Actions**, not a branch. A local `npm run build` is a preview only. The same workflow can be run by hand from the Actions tab (`workflow_dispatch`).

The build fetches the GitHub API for the home page; if that fails, the build fails and the last good page stays live. The workflow sets `GH_BUILD_TOKEN` from the job's `GITHUB_TOKEN`, so the unauthenticated rate limit is not in play; the build reads only `GH_BUILD_TOKEN`, so a stray ambient token cannot break it.

## 2. Why this exists

It is the site served at noahhyden.com.

<!-- BEGIN GENERATED:provenance -->
`apps/site/` first appears **at this path** on **2026-12-30**, authored by **noahhyden**, in commit `97924b8d7883`.

Derived from git history. This is the first time the path appeared, so a rename reads as new.
<!-- END GENERATED:provenance -->

## 3. Decisions

<!-- BEGIN GENERATED:decisions -->
No ADR names this directory in its `Affects` line. The log is [`docs/architecture/adr/`](/docs/architecture/adr/).
<!-- END GENERATED:decisions -->

## Backlinks

<!-- BEGIN GENERATED:backlinks -->
- Up: [`apps/`](/apps/README.md)
- Standard this file follows: [`docs/directory-readme-standard.md`](/docs/directory-readme-standard.md)
<!-- END GENERATED:backlinks -->
