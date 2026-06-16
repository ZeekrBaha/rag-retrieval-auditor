# Validation Report — Phase 1

Date: 2026-06-15. Verdict: **SHIP-READY (Phase 1)**.

## Commands run
- `make check` → **green**:
  - `ruff check .` → All checks passed
  - `ruff format --check .` → 20 files already formatted
  - `mypy` (`--strict`) → no issues found in 20 source files
  - `pytest --cov=src --cov-fail-under=90` → **77 passed, 100.00% line coverage**
- `ragaudit run/gate/compare/explain` on bundled `examples/` → all correct exit codes
  (gate fail → 1, gate pass → 0, compare regression → 1, identical → 0).
- Determinism: `ragaudit run --json` twice → byte-identical JSON (`cmp` clean, 1285 bytes).

## Acceptance criteria
| # | Criterion | Result |
|---|-----------|--------|
| 1 | `uv sync`; `--help` lists 4 commands | ✅ |
| 2 | Metrics correct vs hand-calc fixtures (incl. nDCG) | ✅ independently re-derived |
| 3 | run/gate/compare/explain work end-to-end | ✅ |
| 4 | Gold/run mismatches → warnings, never crash | ✅ |
| 5 | Determinism (byte-identical JSON) | ✅ |
| 6 | `make check` green, ≥90% coverage | ✅ (100%) |
| 7 | Edge cases (empty R impossible, k>retrieved, k<1 rejected, dup ids) | ✅ |

## Independent refutation pass (grader ≠ doer)
A fresh adversarial agent (not the builder) was tasked to **prove the criteria are
NOT met**. It:
- Re-derived nDCG@5 for worked example A from scratch → exact match
  `0.9197207891481876`; aggregate over A+B → exact `0.4598603945740938`.
- Read `metrics.py` line by line; confirmed all four pinned conventions
  (dedup-before-scoring, precision/k, k-scoped MRR, IDCG over `min(|R|,k)`).
- Attacked the CLI with malformed JSONL, empty files, wrong-schema rows, `k=0`,
  `k=1000`, duplicate query_ids, gold/run mismatches, and unicode IDs — **no
  traceback in any case**; bad input exits code 2 with a readable `error:` line.
- Diffed README claimed output against live tool output → byte-for-byte match.
- **Verdict: PASS. Zero defects found.**

## Open notes (not defects)
- `_load_inputs` / `_read_report` catch `ValueError` broadly; correct for Phase 1
  (pure core), but a future deeper `ValueError` would also surface as exit 2.
  Revisit if the core gains failure modes beyond input parsing.

## Out of scope (Phase 2)
Adapters (LlamaIndex/Chroma/FAISS → runs.jsonl), optional LLM-graded relevance
mode, static HTML report, per-chunk failure clustering.
