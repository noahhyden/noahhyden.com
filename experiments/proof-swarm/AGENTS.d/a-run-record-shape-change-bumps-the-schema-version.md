---
applies_to:
  - experiments/proof-swarm/proofswarm/config.py
  - experiments/proof-swarm/run.py
---

## A run record shape change bumps the schema version

Do not silently change the runs/*.json record; bump SCHEMA_VERSION in proofswarm/config.py so old records stay interpretable.
