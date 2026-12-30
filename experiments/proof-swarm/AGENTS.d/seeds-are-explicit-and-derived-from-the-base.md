---
applies_to:
  - experiments/proof-swarm/proofswarm/*.py
  - experiments/proof-swarm/run.py
  - experiments/proof-swarm/scripts/*.py
---

## Seeds are explicit and derived from the base

Seed from config.SEED (sample i: base + i), never a wall clock or unseeded RNG; keep iteration order deterministic; LLM replay is best-effort, so do not claim bit-exactness.
