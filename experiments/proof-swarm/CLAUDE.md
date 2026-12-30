# CLAUDE.md - proof-swarm

Only what is specific to this project; the root [`CLAUDE.md`](../../CLAUDE.md) covers the rest.

## Development discipline

Every change goes through these stages in order.

1. **spec**: what the change covers, what it does not, and how you will know it is correct.
2. **tests-first**: write the tests before the implementation and see them fail for the right reason.
3. **live verification**: run it end to end against real models (`run.py` or `baseline.py`) and assert on behavior.
4. **mutation red-teaming**: run `make mutation` on the pure logic. Every mutant in logic or a data or message
   contract must be killed by a stronger test. Mutants that only change prompt wording, log text or whitespace are
   accepted as equivalent.
5. **docs**: update the README and docstrings in the same change.
6. **100% coverage**: `make cov`, enforced in CI. Model-calling code that cannot run offline is marked
   `# pragma: no cover` with a reason.

## What this project is

A learning sandbox: prize readable, explicit code over cleverness or frameworks. Every prompt sent to a model is
plain and inspectable.

## Tooling

Use **uv** (`uv sync`, `uv run`), with dependencies in `pyproject.toml`. Tests in `tests/` are model-free and
offline; anything needing a live model is a manual experiment.
