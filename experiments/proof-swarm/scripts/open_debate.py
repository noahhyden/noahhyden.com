#!/usr/bin/env python3
"""Debate -> synthesize -> pass through all agents -> debate -> finish.

A staged pipeline over the paper's answerless open questions (imported from
open_questions.py). There is no ground truth, so nothing is scored; the output
is the reasoning trail and the closing position each stage commits to.

Concurrency: several qwen workers run at once (a thread pool over the single
external Ollama daemon on 11434, which serves parallel requests via its own
model runners). We do NOT hand-spawn Ollama servers on new ports - that would
be repo-owned tracked processes and would have to go through ataegina. These
are just concurrent client requests to the shared daemon.

    uv run python scripts/open_debate.py                 # 3 workers
    uv run python scripts/open_debate.py --workers 2

Stages:
  1. DEBATE   - for each open question, two arguers take positions, a judge
                picks the more defensible one. (3 questions run concurrently.)
  2. SYNTHESIS- the three winning positions are assembled into one synthesis,
                then run once through all three roles at once (proposer sharpens
                it, critic attacks it, judge weighs it).
  3. FINAL    - one closing debate on whether the synthesis stays within the
                evidence or overreaches; the judge issues the final ruling.
"""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from proofswarm import config
from proofswarm.llm import Agent

from open_questions import OPEN_QUESTIONS
from run import save_run

MODEL = config.MODELS["prover"]
SEED = config.SEED

# --- Role prompts (open-question variants; the orchestrator's are proof-shaped) ---

ARGUER_SYSTEM = (
    "You are a researcher taking a clear position on an open question that has no "
    "known answer. Argue for the most defensible answer given only the evidence "
    "stated, reasoning step by step in plain words. Be honest about where the "
    "evidence runs out - do not manufacture certainty. End with a line 'ANSWER: ' "
    "giving your one-sentence position."
)

OPEN_JUDGE_SYSTEM = (
    "You are an impartial judge shown two researchers' positions on the same open "
    "question. Neither can be checked against a known answer, so judge by "
    "reasoning quality: which stays truer to the stated evidence, reasons more "
    "carefully, and is more honest about uncertainty. Explain briefly, then end "
    "with 'WINNER: A', 'WINNER: B', or 'WINNER: NEITHER'."
)

PROPOSER_SYSTEM = (
    "You are a researcher writing the tightest defensible combined conclusion from "
    "a synthesis of positions on several open questions. Keep only what the "
    "evidence supports; state uncertainty plainly. End with 'ANSWER: ' and a "
    "one-paragraph combined conclusion."
)

CRITIC_SYSTEM = (
    "You are a strict but fair critic. Read the synthesis and name its weakest and "
    "most overreaching claims - anywhere it says more than the stated evidence "
    "licenses. Be specific. End with 'ANSWER: ' and the single biggest overreach "
    "to fix."
)

# The three analytical laws derived earlier, stated as established results. When
# injected (--laws, default on) this preamble is prepended to every reasoning
# prompt so the agents can tie the open questions back to the v/c ceiling - the
# link they conspicuously failed to make when reasoning without it.
LAWS_CONTEXT = (
    "Established analytical results from the same paper (derived and confirmed in "
    "simulation) that you may use in your reasoning:\n"
    "  Law 1 - governing ratio: for a hop of length d, the light-speed delay is d/c "
    "and the travel time is d/v, so their ratio Lambda = (d/c)/(d/v) = v/c, the "
    "probe's speed in units of light speed, independent of the hop length d.\n"
    "  Law 2 - coordination tax: the wasted-trip ratio p_lag/p_perfect = "
    "(d/v + d/c)/(d/v) = 1 + v/c, so the coordination tax = v/c. This is a "
    "LEADING-ORDER CEILING: its coefficient is at most 1, and the measured "
    "coefficient sits below it and shrinks with field size, because saturation "
    "removes waste the delay would otherwise add.\n"
    "  Law 3 - scale-free: the tax v/c is independent of the hop length d and of the "
    "stellar density, because d cancels in the ratio and density only rescales d by "
    "one common factor.\n\n"
)


def _run(agent: Agent, message: str) -> str:
    """One buffered call (never stream: concurrent streams would interleave)."""
    return agent.ask(message)


def _with_laws(message: str, laws: str) -> str:
    """Prepend the analytical-laws preamble to a prompt when injection is on."""
    return f"{laws}{message}" if laws else message


def debate_open(key: str, question: str, q_index: int,
                temp_low: float, temp_high: float, laws: str) -> dict:
    """Two arguers take positions; a judge picks the more defensible. Sequential
    within one debate; whole debates run concurrently across questions. The two
    arguers sit at opposite ends of the temperature spread so they explore
    genuinely different positions rather than collapsing to one hedge."""
    off = q_index * 10  # keep each question's seeds distinct but reproducible
    arguer_a = Agent("Arguer-A", MODEL, ARGUER_SYSTEM, temperature=temp_low, seed=SEED + off, stream=False)
    arguer_b = Agent("Arguer-B", MODEL, ARGUER_SYSTEM, temperature=temp_high, seed=SEED + off + 2, stream=False)
    judge = Agent("Judge", MODEL, OPEN_JUDGE_SYSTEM, temperature=0.2, seed=SEED + off + 3, stream=False)

    prompt = _with_laws(question, laws)
    pos_a = _run(arguer_a, prompt)
    pos_b = _run(arguer_b, prompt)
    ruling = _run(
        judge,
        f"Open question:\n{question}\n\n=== Position A ===\n{pos_a}\n\n=== Position B ===\n{pos_b}",
    )
    up = ruling.upper()
    winner = "A" if "WINNER: A" in up else "B" if "WINNER: B" in up else "NEITHER"
    chosen = pos_a if winner == "A" else pos_b if winner == "B" else "(judge found neither adequate)"
    return {"key": key, "position_a": pos_a, "position_b": pos_b,
            "ruling": ruling, "winner": winner, "chosen": chosen}


def concurrently(fn, jobs: list, workers: int) -> list:
    """Run fn over jobs with a thread pool; preserve input order in results."""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(lambda job: fn(*job), jobs))


def build_synthesis(debates: list[dict]) -> str:
    """Assemble the three winning positions into one synthesis document."""
    parts = ["Synthesis of debated positions on three open questions from the "
             "light-delay swarm paper (no ground truth exists for any of them):\n"]
    for d in debates:
        parts.append(f"[{d['key']}]  (judge chose position {d['winner']})\n{d['chosen'].strip()}\n")
    return "\n".join(parts)


def main() -> None:
    ap = argparse.ArgumentParser(description="Debate -> synthesize -> all-agents -> debate.")
    ap.add_argument("--workers", type=int, default=3, help="concurrent qwen workers")
    ap.add_argument("--no-laws", action="store_true",
                    help="do NOT inject the derived analytical laws (v/c ceiling etc.)")
    ap.add_argument("--temp-low", type=float, default=0.2, help="low-temperature arguer")
    ap.add_argument("--temp-high", type=float, default=1.2, help="high-temperature arguer")
    args = ap.parse_args()

    laws = "" if args.no_laws else LAWS_CONTEXT
    print(f"Pipeline: model={MODEL}  seed={SEED}  workers={args.workers}  "
          f"laws_injected={not args.no_laws}  temps=({args.temp_low}, {args.temp_high})\n")
    overall_start = time.monotonic()

    # --- Stage 1: DEBATE each open question, concurrently ----------------------
    print("=" * 70)
    print("STAGE 1 - DEBATE (concurrent across questions)")
    print("=" * 70)
    jobs = [(k, q, i, args.temp_low, args.temp_high, laws)
            for i, (k, q) in enumerate(OPEN_QUESTIONS.items())]
    t = time.monotonic()
    debates = concurrently(debate_open, jobs, args.workers)
    print(f"[stage 1 done in {time.monotonic() - t:.0f}s]\n")
    for d in debates:
        print(f"----- {d['key']}: WINNER {d['winner']} -----")
        print(d["chosen"].strip())
        print()

    # --- Stage 2: SYNTHESIS run through all three roles at once -----------------
    print("=" * 70)
    print("STAGE 2 - SYNTHESIS through all agents (concurrent)")
    print("=" * 70)
    synthesis = build_synthesis(debates)
    print(synthesis)

    proposer = Agent("Proposer", MODEL, PROPOSER_SYSTEM, temperature=0.5, seed=SEED, stream=False)
    critic = Agent("Critic", MODEL, CRITIC_SYSTEM, temperature=0.3, seed=SEED + 1, stream=False)
    judge = Agent("Judge", MODEL, OPEN_JUDGE_SYSTEM, temperature=0.2, seed=SEED + 3, stream=False)
    passes = concurrently(
        _run,
        [
            (proposer, _with_laws(f"Synthesis:\n{synthesis}\n\nWrite the tightest defensible combined conclusion.", laws)),
            (critic, _with_laws(f"Synthesis:\n{synthesis}\n\nName its weakest and most overreaching claims.", laws)),
            (judge, f"Synthesis to assess for overreach vs. evidence:\n{synthesis}\n\n"
                    "Position A = 'the synthesis stays within the evidence'. "
                    "Position B = 'the synthesis overreaches'. Rule which is more defensible."),
        ],
        args.workers,
    )
    proposer_out, critic_out, judge_out = passes
    for label, out in (("PROPOSER", proposer_out), ("CRITIC", critic_out), ("JUDGE", judge_out)):
        print(f"\n----- {label} -----\n{out.strip()}")

    # --- Stage 3: FINAL DEBATE and finish --------------------------------------
    print("\n" + "=" * 70)
    print("STAGE 3 - FINAL DEBATE (proposer's conclusion vs. critic's overreach)")
    print("=" * 70)
    final_a = Agent("Final-A", MODEL, ARGUER_SYSTEM, temperature=args.temp_low, seed=SEED + 100, stream=False)
    final_b = Agent("Final-B", MODEL, ARGUER_SYSTEM, temperature=args.temp_high, seed=SEED + 102, stream=False)
    final_judge = Agent("Final-Judge", MODEL, OPEN_JUDGE_SYSTEM, temperature=0.2, seed=SEED + 103, stream=False)

    thesis = (f"Proposed combined conclusion:\n{proposer_out.strip()}\n\n"
              f"Critic's objection:\n{critic_out.strip()}")
    fa = _run(final_a, _with_laws(thesis + "\n\nArgue that the combined conclusion is well-supported and should stand.", laws))
    fb = _run(final_b, _with_laws(thesis + "\n\nArgue that it overreaches beyond the measured evidence and must be narrowed.", laws))
    final_ruling = _run(
        final_judge,
        f"The question: does the combined conclusion stand as-is, or must it be narrowed?\n\n"
        f"=== Position A (stands) ===\n{fa}\n\n=== Position B (narrow it) ===\n{fb}",
    )
    print(f"\n----- FINAL-A (stands) -----\n{fa.strip()}")
    print(f"\n----- FINAL-B (narrow) -----\n{fb.strip()}")
    print(f"\n----- FINAL RULING -----\n{final_ruling.strip()}")

    elapsed = time.monotonic() - overall_start
    result = {
        "laws_injected": not args.no_laws,
        "temps": [args.temp_low, args.temp_high],
        "debates": debates,
        "synthesis": synthesis,
        "proposer": proposer_out,
        "critic": critic_out,
        "judge_overreach": judge_out,
        "final_a": fa,
        "final_b": fb,
        "final_ruling": final_ruling,
    }
    problem = {"statement": "Debate+synthesis pipeline over the paper's open questions",
               "note": "answerless pipeline, no ground truth"}
    run_args = SimpleNamespace(mode="open_debate", rounds=1, samples=len(OPEN_QUESTIONS))
    save_run("open_debate_pipeline", problem, run_args, result, None, elapsed)
    print(f"\n########## PIPELINE COMPLETE ({elapsed:.0f}s) ##########")


if __name__ == "__main__":
    main()
