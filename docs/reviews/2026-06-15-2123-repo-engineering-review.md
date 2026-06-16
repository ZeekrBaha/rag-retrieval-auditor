# Repo Engineering Review — rag-retrieval-auditor (ragaudit)

**Date:** 2026-06-15 21:23 local
**Target:** `~/Desktop/llm-ai-projects/rag-retrieval-auditor` @ `4d32461` (matches `origin/main`, clean tree)
**Reviewer scope:** live tree, all quality gates run, core logic read, determinism verified empirically.

---

## About

Python 3.12 CLI (`ragaudit`) that scores the **retrieval stage of a RAG pipeline in isolation** —
recall@k, precision@k, MRR, nDCG@k, hit@k — over tool-agnostic JSONL (gold + retriever runs),
surfaces worst queries and missed chunks, and gates CI on retrieval regressions. Pure deterministic
math over chunk IDs; no LLM keys, no network. Stack: Typer, Pydantic v2, Jinja2, Rich, uv.

## Verdict

**Ship-ready.** All gates pass on the live tree (77 tests, 100% line coverage, ruff clean, ruff format
clean, `mypy --strict` clean, `pip-audit` no vulns). Determinism is real and empirically confirmed:
two fresh runs produce byte-identical JSON, and the committed `examples/audit.json` matches a fresh run
(no drift). Architecture is clean — pure functional core, typed boundary, thin CLI shell. Only low/polish
items remain; none block shipping.

## What Was Done Well

- **Genuinely pure core.** `metrics.py`, `aggregate.py`, `compare.py`, `gate.py` are side-effect-free
  pure functions of their inputs — no I/O, no globals, no randomness. This is what makes the determinism
  claim hold, and it holds in practice (verified byte-identical).
- **Determinism enforced at the seam.** `json_report.py:to_json` uses `sort_keys=True` + fixed indent +
  no trailing-newline ambiguity, so the JSON artifact is stable and safe as a CI input to `compare`.
- **Every edge case guarded.** `recall_at_k` guards empty relevant; `ndcg_at_k` guards `idcg == 0`;
  `prepare` raises on `k < 1`; aggregate returns all-zeros on empty. No latent ZeroDivisionError.
- **Structured data-quality warnings** (`aggregate.py`): gold/run reconciliation emits explicit warnings
  for duplicate gold ids, gold-missing-from-runs (scored zero), and runs-missing-from-gold (excluded).
  Behavior is explicit, not silent.
- **Clean error UX in CLI.** `_load_inputs` / `_read_report` map `FileNotFoundError`/`ValueError` to a
  readable stderr message + non-zero exit, not a traceback. Exit-code contract is deliberate (gate/compare
  fail = exit 1 for CI branching; usage errors = exit 2).
- **Loader reports the offending line.** `io.py:_load_jsonl` names file + line number on malformed JSON or
  schema-invalid rows — fast to fix bad input. Uses PEP 695 generics (`_load_jsonl[T: BaseModel]`).
- **Real TDD discipline (evidence).** 8 test files mirror the 8 source modules 1:1; metric numbers are
  pinned to hand-derived values in `docs/metrics.md`; 100% line coverage with `--cov-fail-under=90`
  enforced in CI. Test-first is documented in the build ledger and the structure corroborates it.
- **Strong CI gate.** `.github/workflows/ci.yml` runs lint, format-check, `mypy --strict`, pytest+coverage,
  and `pip-audit` on every push/PR. Quality bar is enforced, not aspirational.

## What Was Done Badly

Nothing critical or high. Genuine items, all low/polish:

- **[low] precision@k always divides by `k`.** `precision_at_k` uses `hits / k` even when the retriever
  returned fewer than `k` chunks, so a run that returns 2 chunks (both relevant) at k=5 scores 0.40, not
  1.00. This is a defensible, *documented* pinned convention (`docs/metrics.md`), but it understates
  precision for short result lists and differs from the `hits / min(k, len(retrieved))` definition some
  tools use. Worth a one-line caveat in the README Metrics section so users aren't surprised.
- **[low] `compare`/`gate` assume schema-identical reports.** `evaluate_gate` and `compare_reports` read
  `report.aggregate[metric_key]` directly; a report JSON produced by a future schema with renamed/missing
  metric keys raises a raw `KeyError` instead of a clean "incompatible report" message. Single-tool risk
  today, but a cheap guard would harden the `compare` path across versions.
- **[polish] CI actions will hit Node 20 deprecation.** `actions/checkout@v4` + `astral-sh/setup-uv@v5`
  emit the GitHub Node 20 deprecation warning; bump to checkout@v5 / setup-uv@v6 before the Sept 16, 2026
  cutover.
- **[polish] README has no explicit repo-map section.** It links `docs/architecture.md` (which covers
  layers), but the portfolio §11 "what every file is" table is absent from the README itself. Minor.

## README

Exists and is comprehensive — clears the bar. Covers mental model + why-it-exists (§1), install, input
format, per-command quickstart with **real** bundled output, CI usage, metrics (delegated to
`docs/metrics.md`), architecture link (`docs/architecture.md`), develop/test instructions, and explicit
Phase-2 limitations. Missing only an inline repo-map table (delegated to architecture doc). **No
screenshots required** — this is a CLI, not a UI/dashboard repo.

## TDD / Tests

- **77 tests, 100% line coverage** (299/299 statements), `--cov-fail-under=90` enforced. All pass.
- 1:1 test-to-module mapping (`test_metrics`, `test_aggregate`, `test_compare`, `test_gate`, `test_io`,
  `test_models`, `test_reports`, `test_cli`).
- CLI covered end-to-end via Typer `CliRunner` across all 4 commands.
- Real TDD evidence: metric values pinned to independently hand-derived numbers in `docs/metrics.md`;
  warning-contract and data-quality edge cases have dedicated tests. This is "shows TDD discipline,"
  not merely "has tests."

## Lint / Type / CI

All run on the live tree, all green:

- `uv run ruff check .` → **All checks passed!**
- `uv run ruff format --check .` → **20 files already formatted**
- `uv run mypy` (strict, files=src+tests) → **Success: no issues found in 20 source files**
- `uv run pytest --cov ... --cov-fail-under=90` → **77 passed, 100% coverage**
- CI mirrors all of the above + `pip-audit`.

## Security / Vulnerabilities

- **Confirmed clean:** `uvx pip-audit` → **No known vulnerabilities found**.
- **Attack surface is minimal by design:** no network, no LLM keys, no secrets, no subprocess, no eval.
  Inputs are local JSONL parsed through `json.loads` + Pydantic validation (no `eval`/`yaml.load`).
- **Jinja2 autoescape** is explicitly configured (`select_autoescape`) though output is Markdown, not HTML
  — defensive default, no injection path of concern.
- **Path handling:** user-supplied paths are opened directly (expected for a local CLI); no traversal
  concern in this trust model.
- No confirmed or likely vulnerabilities.

## How To Improve

Ordered by impact (all minor — the repo is already correct):

1. Add a one-line README caveat that precision@k divides by `k` (understates for short result lists).
2. Guard `compare`/`gate` against missing aggregate keys with a clean "incompatible report schema" error.
3. Bump CI actions: `actions/checkout@v5`, `astral-sh/setup-uv@v6` (Node 20 deprecation, Sept 2026).
4. Add an inline repo-map table to the README (or link it more prominently).

## How To Enhance

Beyond correctness (these are Phase-2 / product moves, explicitly out of current scope):

- **Stack adapters** (LlamaIndex / Chroma / FAISS → JSONL) so users don't hand-roll the run format.
- **Per-query JSON in the report** is already there; add an optional **HTML report** for shareable audits.
- **`--k` sweep** (score the same run at k ∈ {1,3,5,10} in one pass) to show the recall/precision tradeoff.
- **Graded relevance** (beyond binary) for nDCG, gated behind an optional flag.
- **Confidence/CI on aggregate means** (bootstrap) so a "regression" can be distinguished from noise on
  small gold sets — strengthens the `compare` gate.

## Verification

| Check | Command | Result |
|-------|---------|--------|
| Tests + coverage | `uv run pytest --cov=src --cov-fail-under=90` | 77 passed, 100% |
| Lint | `uv run ruff check .` | All checks passed |
| Format | `uv run ruff format --check .` | 20 files already formatted |
| Types | `uv run mypy` | Success, 0 issues, 20 files |
| Dep audit | `uvx pip-audit` | No known vulnerabilities |
| Determinism | two `ragaudit run` → `diff` | byte-identical |
| No example drift | fresh run vs `examples/audit.json` | identical |

No checks skipped. No failures.

## Remediation (2026-06-16)

All four "How To Improve" items resolved (TDD where behavior changed):

1. **[done] precision@k caveat** — README "Metrics" section now states precision@k
   divides by `k` (understates short result lists) with the standard-convention note.
2. **[done] gate/compare schema guard** — `aggregate.validate_aggregate` rejects a
   report whose `aggregate` is missing any of the 5 metric keys with a clean
   `ValueError("incompatible report: aggregate missing metric(s) …")`. Wired into
   `evaluate_gate` and `compare_reports`; CLI `compare` maps it to exit 2 (was a raw
   `KeyError` traceback). Covered by 3 new tests (unit gate, unit compare, CLI e2e).
3. **[done] CI actions bumped** — `actions/checkout@v5`, `astral-sh/setup-uv@v6`
   (Node 20 deprecation).
4. **[done] README repo-map table** — inline "Repo map" section added.

Post-fix gates: **80 tests pass, 100% line coverage**, ruff + `mypy --strict` clean,
no example drift. Phase-2 "How To Enhance" items remain intentionally out of scope.

## Saved Observations

`docs/reviews/2026-06-15-2123-repo-engineering-review.md` (this file).
