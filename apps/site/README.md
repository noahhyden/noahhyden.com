<!-- noah:dir-readme v1 verified_as_of=2026-12-30 owner=@noahhyden -->

# `apps/site/`

Source for [noahhyden.com](https://noahhyden.com), a personal site for Noah Hyden, prerendered to static, zero-JavaScript HTML.

## 1. What is here

<!-- BEGIN GENERATED:inventory -->
<!-- END GENERATED:inventory -->

**What belongs here.** The site and everything only it uses. It is authored in [pimas](https://github.com/noahhyden/pimas) (a from-scratch reactive UI framework, published to npm as `pimas-ui`). The source of truth is `src/`. `build.mjs` renders it to `dist/`, and GitHub Actions uploads that to GitHub Pages on every push to `main`. No build output is committed.

## Properties

- **Zero JavaScript by default.** Pages are rendered to HTML in Node at build time by the string backend in pimas-ui/server. The static shell ships 0 KB of script.
- **Zero external requests at runtime.** Fonts are self-hosted (vendored from Fontsource, woff2 only), and GitHub data is fetched at build time, not in the browser. Nothing on a served page reaches a third-party origin.
- **Interactive islands ship JS only where used.** The few interactive components (`src/islands/`) are built as their own lazy-loaded client bundles; only a page that mounts an island loads any script, and then only that page.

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
| `/` | `src/pages/index.tsx` |
| `/projects/` | `src/pages/projects.tsx` (repos pulled from the GitHub API at build time) |
| `/papers/` | `src/pages/papers.tsx` |
| `/pimas/` | `src/pages/pimas.tsx` |

## Layout

```
apps/site/
  build.mjs            the whole build (route loop, islands, fonts, sitemap)
  package.json         build/serve scripts; pimas-ui + fonts as deps
  src/
    design.ts          colour/type tokens, base CSS, <head> builder, metric sentinels
    components/        Shell, Nav, Footer, Azulejo, icons
    pages/             one .tsx per route (export default + `export const meta`)
    islands/           interactive components shipped as lazy client bundles
```

Build output lands in `dist/` (gitignored).

## Deploy

Deploys are automatic. `.github/workflows/site-deploy.yml` builds the site on every push to `main` and uploads `dist/` to GitHub Pages with actions/deploy-pages; the Pages source is **GitHub Actions**, not a branch. A local `npm run build` is a preview only. The same workflow can be run by hand from the Actions tab (`workflow_dispatch`).

The build fetches the GitHub API for `/projects/` and `/papers/`. A failed fetch fails the build rather than publishing an empty page. The workflow sets `GH_BUILD_TOKEN` from the job's `GITHUB_TOKEN`, so the unauthenticated rate limit is not in play; the build reads only `GH_BUILD_TOKEN`, so a stray ambient token cannot break it.

## 2. Why this exists

It is the site served at noahhyden.com.

<!-- BEGIN GENERATED:provenance -->
<!-- END GENERATED:provenance -->

## 3. Decisions

<!-- BEGIN GENERATED:decisions -->
<!-- END GENERATED:decisions -->

## Backlinks

<!-- BEGIN GENERATED:backlinks -->
<!-- END GENERATED:backlinks -->
