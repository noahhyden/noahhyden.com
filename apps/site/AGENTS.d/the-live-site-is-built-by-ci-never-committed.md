---
applies_to:
  - ".github/workflows/site-ci.yml"
  - ".github/workflows/site-deploy.yml"
  - "apps/site/build.mjs"
  - "apps/site/package.json"
---
## The live site is built by CI and never committed

`.github/workflows/site-deploy.yml` builds `apps/site/` on pushes to `main` that touch it and uploads `apps/site/dist/` to Pages, so never commit rendered HTML, islands, fonts or `sitemap.xml`, and never add back a promote step.
