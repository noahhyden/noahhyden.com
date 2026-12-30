"""Thin wrapper around a local Ollama model; the only seam to swap backends."""

from __future__ import annotations

from dataclasses import dataclass, field

import ollama

from .config import OLLAMA_HOST, SEED

# One client, pointed at the configured host (override via OLLAMA_HOST env var).
_client = ollama.Client(host=OLLAMA_HOST)


@dataclass
class Agent:
    """One model instance playing one role (prover, critic, judge, ...)."""

    name: str
    model: str
    system: str
    temperature: float = 0.7
    seed: int = SEED  # fixed by default -> reproducible on this machine
    stream: bool = True  # print tokens live as the model generates them
    # Kept so you can inspect exactly what an agent has seen.
    transcript: list[dict] = field(default_factory=list)

    def ask(self, user_message: str, remember: bool = False) -> str:
        """Send a message and return the reply; `remember` keeps the exchange in the transcript."""
        messages = [{"role": "system", "content": self.system}]
        messages.extend(self.transcript)
        messages.append({"role": "user", "content": user_message})
        options = {"temperature": self.temperature, "seed": self.seed}

        if self.stream:
            parts: list[str] = []
            for chunk in _client.chat(
                model=self.model, messages=messages, options=options, stream=True
            ):
                piece = chunk["message"]["content"]
                print(piece, end="", flush=True)
                parts.append(piece)
            print()  # final newline after the streamed reply
            reply = "".join(parts)
        else:
            response = _client.chat(model=self.model, messages=messages, options=options)
            reply = response["message"]["content"]

        if remember:
            self.transcript.append({"role": "user", "content": user_message})
            self.transcript.append({"role": "assistant", "content": reply})

        return reply

    def reset(self) -> None:
        self.transcript.clear()


def available_models() -> list[str]:
    """Model ids currently pulled into Ollama, for a friendly error message."""
    try:
        return [m["model"] for m in _client.list().get("models", [])]
    except Exception:
        return []
