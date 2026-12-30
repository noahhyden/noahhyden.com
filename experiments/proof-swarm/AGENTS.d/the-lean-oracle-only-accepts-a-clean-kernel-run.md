---
applies_to:
  - experiments/proof-swarm/proofswarm/lean_oracle.py
  - experiments/proof-swarm/formal/ProofSwarm/Parity.lean
---

## The Lean oracle accepts only a clean kernel run

Reject sorry, admit and any error in output even on exit 0; a runner raises TimeoutError; each LEAN_STATEMENTS entry keeps a reference proof in Parity.lean; CI never runs real Lean.
