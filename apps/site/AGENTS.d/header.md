# noahhyden.com Site Guide for AI Agents (`apps/site/`)

> Static site authored in pimas and prerendered to HTML, published to GitHub Pages.

---

## Directory Topology

```
apps/site/
├── build.mjs          # route table, esbuild, prerender; writes dist/ (CNAME, sitemap, fonts)
└── src/
    ├── pages/         # one file per route
    ├── components/    # Shell, Nav, Footer, primitives
    ├── islands/       # the only client-side JS; boot.ts lazy-mounts it
    ├── design.ts      # design tokens and <head> HTML
    └── gh.ts          # GitHub API headers for build-time fetches
```

## Commands

Run in `apps/site/`: `npm ci`, then `npm run build` (output in `dist/`), or `npm run serve` to rebuild on changes under `src/`.

---

## Site Rules
