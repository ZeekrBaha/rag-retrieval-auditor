# Architecture

One-way data flow, lower layers never depend on higher ones. Every effect is
visible in a return value (a model), not a hidden side effect — the metrics core
is pure, and only the CLI and reporters touch the filesystem.

```
CLI (cli.py: run · gate · compare · explain)        # Typer + Rich; owns exit codes
  │
  ▼
io.py        load_gold / load_runs  ──▶  models.GoldItem / RunItem   (JSONL → typed)
  │
  ▼
aggregate.py build_report           ──▶  matches gold↔runs, emits warnings
  │            (delegates scoring to ↓)
  ▼
metrics.py   pure functions: recall/precision/mrr/ndcg/hit, score_query
  │
  ▼
models.AuditReport
  │
  ├─▶ reports/json_report.py   to_json / write_json   (sorted, deterministic)
  ├─▶ reports/markdown.py      to_markdown (Jinja2 template)
  ├─▶ gate.py                  evaluate_gate → pass/fail
  └─▶ compare.py               compare_reports → regression deltas
```

## Dependency direction (pinned)
`models → metrics → aggregate → {reports, gate, compare} → cli`. Nothing below
imports anything above. `models.py` imports only Pydantic.

## Layer responsibilities
- **models** — the typed boundary; the only place schema is defined.
- **metrics** — pure, deterministic math over chunk IDs. No I/O, no globals, no
  randomness. This is the layer the tests pin hardest (see `docs/metrics.md`).
- **aggregate** — the *only* place gold/run reconciliation happens; turns every
  mismatch into a structured warning instead of an exception.
- **reports / gate / compare** — consume an `AuditReport`; never re-score.
- **cli** — thin shell: load → call core → render (Rich) → map outcome to exit
  code. All input/usage errors exit non-zero with a readable message.

## Determinism guarantees
- No wall-clock, randomness, or network anywhere in the package.
- JSON output is `sort_keys=True` → byte-identical for identical inputs (verified
  by a determinism test and used as the `compare` input contract).
