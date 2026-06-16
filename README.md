# RAG Retrieval Auditor (`ragaudit`)

Deterministic, retrieval-only quality auditor for RAG systems. It scores the
**retrieval stage in isolation** — `recall@k`, `precision@k`, `MRR`, `nDCG@k`,
`hit@k` — surfaces the worst queries and the chunks they missed, and **fails CI**
when retrieval quality regresses.

**Why this exists.** Everyone ships broad LLM *observability platforms*. Almost
nobody isolates the **retrieval stage** — the part of RAG that fails most. This
tool does exactly that, and only that:

- **Retrieval-only** — no generation, hallucination, or answer-quality scoring.
- **Deterministic** — pure math over chunk IDs. Same inputs → byte-identical
  output. No LLM keys, no network.
- **CI-gate-native** — `gate` and `compare` return non-zero exit codes so a
  retrieval regression breaks the build.

## Install

```bash
uv sync
```

## Input format (tool-agnostic JSONL)

**Gold set** (`examples/gold.jsonl`) — one labeled query per line:

```json
{"query_id": "q_001", "query": "how to reset password", "relevant_chunk_ids": ["c_12", "c_88"]}
```

**Retriever output** (`examples/runs.jsonl`) — ranked chunk IDs per query (order
is the rank):

```json
{"query_id": "q_001", "retrieved_chunk_ids": ["c_88", "c_03", "c_12", "c_50", "c_19"]}
```

Any retriever (Chroma, FAISS, LlamaIndex, a hand-rolled one) can emit this.

## Quickstart (real output from the bundled `examples/`)

### `run` — audit a retrieval run

```bash
uv run ragaudit run --gold examples/gold.jsonl --runs examples/runs.jsonl --k 5 \
  --out examples/audit.md --json examples/audit.json
```

Produces ([examples/audit.md](examples/audit.md)):

```
# RAG Retrieval Audit

**k** = 5 · **queries** = 5

## Aggregate (mean over queries)

| Metric | Value |
|--------|-------|
| recall@k | 0.7333 |
| precision@k | 0.2800 |
| MRR | 0.7000 |
| nDCG@k | 0.6349 |
| hit@k | 0.8000 |

## Worst 5 queries (lowest recall first)

| query_id | recall@k | precision@k | MRR | nDCG@k | hit@k | missed |
|----------|----------|-------------|-----|--------|-------|--------|
| q_002 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | c_5 |
| q_005 | 0.6667 | 0.4000 | 1.0000 | 0.7039 | 1 | c_62 |
| q_004 | 1.0000 | 0.2000 | 0.5000 | 0.6309 | 1 | — |
| q_001 | 1.0000 | 0.4000 | 1.0000 | 0.9197 | 1 | — |
| q_003 | 1.0000 | 0.4000 | 1.0000 | 0.9197 | 1 | — |
```

### `gate` — fail CI on a threshold breach

```bash
uv run ragaudit gate --gold examples/gold.jsonl --runs examples/runs.jsonl --k 5 \
  --min-recall 0.9
# FAIL recall_at_k 0.7333 (min 0.9000)
# gate failed: recall_at_k 0.7333 below threshold 0.9000
# exit code 1
```

Available thresholds: `--min-recall`, `--min-precision`, `--min-mrr`,
`--min-ndcg`, `--min-hit`. Only the ones you pass are enforced; a metric passes
its check when its value is `>=` the threshold.

### `compare` — flag a regression between two runs

```bash
uv run ragaudit compare --baseline base.json --candidate new.json --tolerance 0.0
#                  Compare (tolerance=0.0000)
# │ recall_at_k    │   0.7333 │    0.4333 │ -0.3000 │ REGRESSED │
# ...
# regression detected   (exit code 1)
```

A metric regresses when `candidate - baseline < -tolerance`; with the default
tolerance `0.0`, any drop fails.

### `explain` — drill into one query

```bash
uv run ragaudit explain --gold examples/gold.jsonl --runs examples/runs.jsonl --k 5 \
  --query-id q_005
# shows expected chunks, the returned top-k with rank + relevance, and what was missed (c_62)
```

## Use in CI

```yaml
- name: Retrieval gate
  run: uv run ragaudit gate --gold gold.jsonl --runs runs.jsonl --k 5 --min-recall 0.8 --min-mrr 0.6
```

## Metrics

Definitions, conventions (dedup, precision divides by `k`, k-scoped MRR,
edge-case behavior), and hand-derived worked examples live in
[docs/metrics.md](docs/metrics.md). Architecture is in
[docs/architecture.md](docs/architecture.md).

> **Convention — `precision@k` divides by `k`, not by the number returned.** A
> run that returns 2 chunks (both relevant) at `k=5` scores `0.40`, not `1.00`.
> This is the standard pytrec_eval/ranx convention; if you prefer
> `hits / min(k, len(retrieved))`, score with a `k` equal to your result length.

## Repo map

| Path | What it is |
|------|-----------|
| `src/ragaudit/models.py` | Pydantic v2 schema — the typed boundary (gold/runs/metrics/report) |
| `src/ragaudit/metrics.py` | Pure, deterministic metric math (recall/precision/MRR/nDCG/hit) |
| `src/ragaudit/aggregate.py` | Gold↔run matching, warnings, `AuditReport`; `validate_aggregate` |
| `src/ragaudit/io.py` | JSONL loaders with line-numbered errors |
| `src/ragaudit/gate.py` | Threshold pass/fail (CI gate) |
| `src/ragaudit/compare.py` | Baseline-vs-candidate regression deltas |
| `src/ragaudit/reports/` | JSON (sorted, byte-stable) + Markdown (Jinja2) reporters |
| `src/ragaudit/cli.py` | Typer CLI: `run` · `gate` · `compare` · `explain` |
| `examples/` | Runnable sample gold/runs + golden audit output |
| `docs/metrics.md` | Metric formulas, conventions, worked examples |
| `docs/architecture.md` | Layers + dependency direction |
| `tests/` | 1:1 test file per source module |

## Develop

```bash
make check   # ruff lint + format check, mypy --strict, pytest with coverage
```

TDD throughout; 100% line coverage; `mypy --strict` clean. Phase 2 (adapters for
LlamaIndex/Chroma/FAISS, optional LLM-graded relevance, HTML report) is out of
scope for the deterministic core.
