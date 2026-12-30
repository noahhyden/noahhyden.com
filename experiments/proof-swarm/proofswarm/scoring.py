"""Score the stated answer against ground truth; does not judge whether the proof is rigorous."""

from __future__ import annotations

import re


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", text.lower())


def extract_answer(text: str) -> str:
    """Pull the model's final claim (the 'ANSWER:' line, else a fallback)."""
    match = re.search(r"ANSWER:\s*(.+)", text, re.IGNORECASE)
    return match.group(1).strip() if match else text.strip()[:120]


def score(proof_text: str, expected_answer: str) -> dict:
    """Return {correct, expected, got}; every token of `expected_answer` must appear in the answer."""
    got = extract_answer(proof_text)
    got_norm = set(_normalize(got).split())
    expected_tokens = [t for t in _normalize(expected_answer).split() if t]
    correct = bool(expected_tokens) and all(t in got_norm for t in expected_tokens)
    return {"correct": correct, "expected": expected_answer, "got": got}
