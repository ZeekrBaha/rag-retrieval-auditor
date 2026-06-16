# Repo Engineering Re-Review — rag-retrieval-auditor (ragaudit)

**Date:** 2026-06-15 21:31 local
**Target:** `~/Desktop/llm-ai-projects/rag-retrieval-auditor` @ `752a797` (matches `origin/main`, clean tree)
**Prior review:** `docs/reviews/2026-06-15-2123-repo-engineering-review.md` (@ `4d32461`)
**Scope:** reopened live tree, re-ran all gates, diffed the fix commit, re-verified determinism.

---

## About

Same project: Python 3.12 CLI `ragaudit` — deterministic, retrieval-only RAG quality auditor (recall@k,
precision@k, MRR, nDCG@k, hit@k) over JSONL, with CI gate + regression compare. This pass verifies the
fixes landed in commit `752a797` ("Address engineering review").

## Verdict

**Ship-ready — all prior findings resolved, no regressions.** Every gate green on the live tree
(80 tests, 100% coverage, ruff/format/mypy-strict clean, pip-audit clean). Determinism intact
(byte-identical, no example drift). All four "How To Improve" items from the prior review are fixed,
each with tests. No new issues introduced.

## Prior Findings — Status

| # | Prior finding | Status | Evidence |
|---|---------------|--------|----------|
| 1 | precision@k divides by `k` — needs README caveat | **Fixed** | `README.md:127` — blockquote convention note (pytrec_eval/ranx framing + workaround) |
| 2 | `compare`/`gate` raw `KeyError` on schema mismatch | **Fixed** | `aggregate.py:validate_aggregate` raises `ValueError("incompatible report: aggregate missing metric(s) …")`; called in `compare_reports` and `evaluate_gate`; tests in `test_compare.py`, `test_gate.py` |
| 3 | CI actions hit Node 20 deprecation | **Fixed** | `ci.yml` now `actions/checkout@v5`, `astral-sh/setup-uv@v6` |
| 4 | README lacks inline repo-map | **Fixed** | `README.md:132` — `## Repo map` section added |

## Fix-Commit Review (`752a797`)

- **Schema guard is well-designed.** `validate_aggregate` is defined once in `aggregate.py` and reused by
  both `compare` and `gate` — single source of truth, keyed off the canonical `METRIC_KEYS` tuple. The
  old private `_METRIC_KEYS` is retained as a backwards-compatible alias, so nothing downstream broke.
  Error message names the *missing* keys, not a generic failure.
- **No import cycle.** `compare.py` and `gate.py` now import from `aggregate.py`; `aggregate.py` imports
  only `metrics`/`models`. Dependency direction stays one-way (gate/compare → aggregate → metrics/models).
- **Guard is tested, not just added.** `test_compare.py` (+9 lines) and `test_gate.py` (+8 lines) exercise
  the missing-key path; coverage rose 299→312 statements, still 100%. +3 tests (77→80).
- **README caveat is accurate and actionable** — frames the `hits/k` choice as the standard
  pytrec_eval/ranx convention and gives the exact workaround (`k = result length`). Not just a disclaimer.

## Gates (all re-run on live tree, all green)

| Check | Command | Result |
|-------|---------|--------|
| Tests + coverage | `uv run pytest --cov=src --cov-fail-under=90` | **80 passed, 100%** (312/312 stmts) |
| Lint | `uv run ruff check .` | All checks passed |
| Format | `uv run ruff format --check .` | 20 files already formatted |
| Types | `uv run mypy` | Success, 0 issues, 20 files |
| Dep audit | `uvx pip-audit` | No known vulnerabilities |
| Determinism | fresh `run` vs `examples/audit.json` | byte-identical, no drift |

## Remaining Items

None blocking. The prior review's "How To Enhance" list (Phase 2 — stack adapters, HTML report, `--k`
sweep, graded relevance, bootstrap CI on means) remains the forward roadmap and is explicitly out of
scope for the deterministic core. Nothing else outstanding.

## Saved Observations

`docs/reviews/2026-06-15-2131-repo-engineering-rereview.md` (this file).
