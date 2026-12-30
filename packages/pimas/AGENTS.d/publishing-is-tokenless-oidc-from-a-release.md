---
applies_to:
  - packages/pimas/.github/workflows/publish.yml
---

## Publishing is tokenless OIDC from a GitHub Release

`publish.yml` mints a short-lived npm credential from its `id-token` permission, so never add `NODE_AUTH_TOKEN` - a stray empty token env shadows OIDC and the publish fails. The publisher is pinned to noahhyden/pimas and that filename.
