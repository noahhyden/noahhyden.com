"""Central configuration: models, sampling and backend."""

from __future__ import annotations

import os

# Bump whenever the shape of a runs/*.json record changes.
SCHEMA_VERSION = 1

# Fixed seed for reproducible sampling. `vote` mode deliberately varies it.
SEED = 42

# Ollama server address; override with the OLLAMA_HOST env var.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# One model for every role, a clean baseline before per-role models add a confound.
_BASELINE_MODEL = "qwen2.5:3b"
MODELS = {
    "prover": _BASELINE_MODEL,
    "critic": _BASELINE_MODEL,
    "judge": _BASELINE_MODEL,
}

# Per-role default sampling temperature.
TEMPERATURES = {
    "prover": 0.7,
    "critic": 0.3,
    "prover_b": 0.9,
    "judge": 0.2,
}
