---
applies_to:
  - experiments/proof-swarm/ataegina.config.sh
  - experiments/proof-swarm/scripts/*.py
---

## Processes on ports go through ataegina

Start anything this project listens or tracks with ataegina up, never a hardcoded port or bare server; the shared Ollama daemon on 11434 is external, so do not spawn more.
