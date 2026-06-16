# Constitution — RAG Retrieval Auditor

Immutable principles. Every downstream doc, commit, and prompt obeys these. If a
later doc conflicts, the constitution wins.

## Hard rules

1. **Test-first (Iron Law).** No production code without a failing test first.
   RED → watch it fail for the right reason → GREEN (minimal code) → watch it
   pass → REFACTOR. Code written before its test is deleted and restarted.
2. **Retrieval-only scope.** We grade *only* whether a retriever returned the
   right chunk IDs. No generation, hallucination, or answer-quality scoring. The
   narrow scope is the product. Out-of-scope features are escalated, not invented.
3. **Deterministic core.** Metrics are pure math over IDs. Same inputs →
   byte-identical JSON output. No randomness, no wall-clock in output, no network,
   no LLM keys in the Phase 1 core.
4. **No invented business rules.** Unknown thresholds, formulas, or edge-case
   behavior are marked `ASSUMPTION` and surfaced — never silently guessed. Metric
   formulas are cited in `docs/metrics.md` and pinned by hand-calculated fixtures.
5. **Fail loud, never crash on bad data.** Gold/run mismatches (query in gold but
   not in runs, duplicate IDs, empty sets) become structured `warnings` in the
   report, not exceptions.
6. **Verify in runtime, not compile-clean alone.** "Done" requires `make check`
   green (ruff + mypy strict + pytest ≥90%) AND the bundled `examples/` demo
   producing real output that matches a committed golden report.
7. **Grader ≠ doer.** Before declaring Phase 1 done, an independent refutation
   pass tries to prove acceptance criteria are NOT met. Default to "not done"
   until refutation fails.

## Inherited

From global `~/.claude/CLAUDE.md`: TDD mandatory; `uv` is the package manager;
simplicity first; minimal diffs; readability over cleverness; handle edge cases.

## Stack (pinned)

uv · Python ≥3.12 · Typer · Pydantic v2 · Jinja2 (Markdown report) · Rich (CLI
output) · pytest + pytest-cov · ruff · mypy strict. Mirrors the proven RepoRadar
stack. No web framework, no DB, no network in Phase 1.
