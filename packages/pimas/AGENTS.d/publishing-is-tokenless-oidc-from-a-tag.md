---
applies_to:
  - .github/workflows/pimas-publish.yml
  - packages/pimas/package.json
---

## Publishing is tokenless OIDC from a pimas-v tag

`pimas-publish.yml` gets a short-lived npm credential from `id-token`; never add `NODE_AUTH_TOKEN`, a stray empty one shadows OIDC and the publish fails. npm pins the publisher to noahhyden/noahhyden.com and that filename.
