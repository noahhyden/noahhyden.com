#!/usr/bin/env python3
"""Manual experiment: pose the paper's NON-analytic findings as open questions.

The analytic laws (Lambda = v/c, tax = v/c) have clean derivations and a known
answer. This script does the opposite: it takes the empirical, simulation-only
results from the light-delay swarm paper - the ones the paper deliberately does
*not* extrapolate - and asks the swarm to reason about them anyway. There is no
ground truth here, so nothing is scored (build_scored returns None without an
"answer" key). The point is to *synthesize what the models say*, and to see how
much they agree with each other, not whether they are right.

These questions are kept OUT of problems/problems.json on purpose: that suite is
the scoreable one, and CLAUDE.md binds every entry there to a ground-truth
answer. This is a live-model experiment, seeded and written to runs/ like any
other, but answerless by design.

    uv run python scripts/open_questions.py            # sample, buffered
    uv run python scripts/open_questions.py --stream   # watch each sample live
"""

from __future__ import annotations

import argparse
import time
from collections import Counter
from types import SimpleNamespace

from proofswarm import config
from proofswarm.llm import Agent
from proofswarm.scoring import extract_answer

from run import save_run

# An open-question framing, NOT the prover's "prove this" framing. We want a
# reasoned position with an explicit committed answer, so votes are comparable.
OPEN_SYSTEM = (
    "You are a thoughtful researcher reasoning about a simulation result whose "
    "true answer is unknown. You will be given what a study measured and an open "
    "question it did not resolve. Reason step by step from the evidence given, in "
    "plain words. Do not pretend to certainty you do not have; say what the "
    "evidence supports and where it runs out. End with a line 'ANSWER: ' giving "
    "your best single-sentence answer to the open question."
)

# Faithful paraphrases of the paper's simulated findings, each ending in a
# question the paper explicitly leaves open.
OPEN_QUESTIONS = {
    "galactic_extrapolation": (
        "A simulation measured a 'coordination tax' (extra wasted probe journeys "
        "caused by light-speed-delayed knowledge, as a fraction of the journeys a "
        "perfect-information swarm already wastes). It shrinks with system size: "
        "about 20% of the perfect-information waste at 256 stars, falling to about "
        "1.3% at 262,144 stars - a decline of roughly 7 percentage points per "
        "decade of star count, convex and monotone, with no sign of a floor over "
        "that 1024x range. A real galaxy has about 100 billion stars, five orders "
        "of magnitude beyond the largest field measured.\n\n"
        "Open question: at true galactic scale, does the coordination tax keep "
        "shrinking toward zero, level off at some nonzero floor, or reverse and "
        "grow? What does the measured trend actually license you to conclude, and "
        "what would you refuse to conclude?"
    ),
    "branching_limit": (
        "In the same simulation the coordination tax GROWS with the replication "
        "branching factor (how many offspring each settled star launches) and does "
        "NOT saturate over the range tested: at directed-energy speed it was about "
        "1.3%, 3.7%, 4.8%, 7.0%, 8.8% for 2, 3, 4, 8, 16 offspring - climbing "
        "roughly linearly in the logarithm of the branching factor, because more "
        "offspring create more simultaneous races for the same star.\n\n"
        "Open question: if a probe could branch into hundreds or thousands of "
        "offspring, would the coordination tax keep growing without bound, or is "
        "there a ceiling - and if there is a ceiling, what physical fact sets it?"
    ),
    "physical_floor": (
        "The simulation reported the coordination tax for a probe that only checks "
        "the map at its stopping points. A probe that instead listens to beacons "
        "continuously in flight can abort a doomed trip the moment an overtaking "
        "beacon reaches it; in simulation this drove the count of completed wasted "
        "trips to exactly zero and cut wasted travel below even the "
        "perfect-information baseline. So most of the measured cost is protocol, "
        "not physics. What remains is the partial distance a probe covers toward a "
        "doomed star before the relatively slower beacon catches up to it.\n\n"
        "Open question: is there a hard physical floor to the coordination cost "
        "that no communication protocol, however clever, can remove? If so, what "
        "sets its size?"
    ),
}


def main() -> None:
    ap = argparse.ArgumentParser(description="Open (answerless) questions from the paper.")
    ap.add_argument("--samples", type=int, default=5, help="samples per question")
    ap.add_argument("--stream", action="store_true", help="stream each sample live")
    args = ap.parse_args()

    print(f"Open-question synthesis: model={config.MODELS['prover']}  "
          f"seed={config.SEED}  samples={args.samples}\n")

    for key, question in OPEN_QUESTIONS.items():
        print("=" * 70)
        print(f"OPEN QUESTION: {key}")
        print("=" * 70)
        print(question)

        # Self-consistency style: sample the same question several times with
        # per-sample seeds derived from the base, at raised temperature for
        # diversity, and collect the committed ANSWER lines.
        base_seed = config.SEED
        answers, samples = [], []
        start = time.monotonic()
        for i in range(args.samples):
            agent = Agent("Researcher", config.MODELS["prover"], OPEN_SYSTEM,
                          temperature=0.8, seed=base_seed + i, stream=args.stream)
            print(f"\n[sample {i + 1}]")
            reply = agent.ask(question)
            if not args.stream:
                print(reply)
            ans = extract_answer(reply)
            answers.append(ans)
            samples.append({"seed": base_seed + i, "answer": ans, "full": reply})
        elapsed = time.monotonic() - start

        print("\n--- committed answers ---")
        for i, a in enumerate(answers):
            print(f"  [{i + 1}] {a}")

        # There is no correct answer, so we do not vote a winner; we record the
        # spread. Identical strings are rare for open prose, so this mostly
        # reports "how many distinct positions did the model take".
        distinct = len(set(answers))
        print(f"\n[{distinct} distinct answer(s) across {args.samples} samples]")

        problem = {"statement": question, "note": "open question, no ground truth"}
        run_args = SimpleNamespace(mode="open", rounds=0, samples=args.samples)
        result = {"open_question": key, "samples": samples,
                  "distinct_answers": distinct}
        save_run(key, problem, run_args, result, None, elapsed)

    print("\n########## OPEN-QUESTION SYNTHESIS COMPLETE ##########")


if __name__ == "__main__":
    main()
