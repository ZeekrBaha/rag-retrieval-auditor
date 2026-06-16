# Progress — RAG Retrieval Auditor (live handoff log)

Update after **every** task. A task is "done" only once its test went RED→GREEN
and the full suite is green.

## Source of truth
- Spec/design: `/Users/baha/Desktop/2026-06-16-rag-retrieval-auditor-plan.md`
- Principles: `docs/implementation/constitution.md`
- Metric formulas + worked examples: `docs/metrics.md`

## Phase 1 task ledger
| # | Task | State |
|---|------|-------|
| 0 | Scaffold (uv pkg, pyproject, Makefile, CI, gitignore, dirs) | ✅ done + `uv sync` green |
| 1 | Pydantic models (GoldItem, RunItem, QueryMetrics, AuditReport) | ✅ RED→GREEN, 6 tests |
| 2 | Loaders: jsonl gold/runs + validation + mismatch warnings | ✅ RED→GREEN, 6 tests |
| 3 | Metrics engine (recall/precision/mrr/ndcg/hit, pure) | ✅ RED→GREEN, 20 tests |
| 4 | Aggregator → AuditReport | ✅ RED→GREEN, 10 tests |
| 5 | Reporters: Markdown (Jinja2) + JSON | ✅ RED→GREEN, 10 tests |
| 6 | `gate` command (thresholds → exit code) | ✅ RED→GREEN, 6 tests |
| 7 | `compare` command (regression deltas) | ✅ RED→GREEN, 6 tests |
| 8 | `run` / `explain` / `gate` / `compare` CLI wiring | ✅ RED→GREEN, 13 tests |
| 9 | Bundled `examples/` + golden report + README real output | ✅ determinism verified byte-identical |
| 10 | Independent refutation pass + validation-report.md | ✅ refutation PASS, 0 defects |

## Status
`make check` green: ruff lint + format clean, mypy --strict clean, **77 tests
pass, 100% line coverage**. All four CLI commands verified end-to-end on the
bundled examples with correct exit codes. JSON output verified byte-identical
across two runs.

## In flight
Task 10 — independent refutation pass.

## Decisions / rejected approaches
- Dropped httpx + rapidfuzz from RepoRadar stack — no network, no fuzzy matching
  needed. Added jinja2 for the Markdown report template.
- **`explain` recomputes from gold+runs**, not from a saved `audit.json` (the
  plan sketched the latter). The report intentionally does not store raw
  retrieved/relevant IDs, so explain re-derives them deterministically — keeps
  the JSON artifact lean and self-consistent.
- **MRR is k-scoped** (first relevant within top-k) for consistency with the
  other @k metrics. Documented in `docs/metrics.md`.
- **precision@k divides by k** (not by len(retrieved)) — standard convention.
- **Missing run for a gold query** scored as zero-retrieval + warning, so missing
  retriever output cannot silently inflate scores.
