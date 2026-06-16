"""Typer CLI: ``run``, ``gate``, ``compare``, ``explain``.

The CLI is a thin shell over the library: it loads inputs, calls the deterministic
core, renders output via Rich, and maps outcomes to exit codes (gate/compare fail
with exit 1 so CI can branch on them). All input/usage errors exit non-zero with a
readable message rather than a traceback.
"""

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ragaudit.aggregate import build_report
from ragaudit.compare import compare_reports
from ragaudit.gate import GateThresholds, evaluate_gate
from ragaudit.io import load_gold, load_runs
from ragaudit.metrics import prepare
from ragaudit.models import AuditReport
from ragaudit.reports.json_report import write_json
from ragaudit.reports.markdown import to_markdown, write_markdown

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="RAG Retrieval Auditor — deterministic, retrieval-only RAG quality auditor.",
)
console = Console()
err_console = Console(stderr=True)


def _load_inputs(gold: Path, runs: Path, k: int) -> AuditReport:
    """Load gold+runs and build the audit report, mapping errors to a clean exit."""
    try:
        gold_items = load_gold(gold)
        run_items = load_runs(runs)
        return build_report(gold_items, run_items, k)
    except (FileNotFoundError, ValueError) as exc:
        err_console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=2) from exc


def _aggregate_table(report: AuditReport) -> Table:
    table = Table(title=f"Aggregate (k={report.k}, queries={report.n_queries})")
    table.add_column("metric")
    table.add_column("value", justify="right")
    for key in ("recall_at_k", "precision_at_k", "mrr", "ndcg_at_k", "hit_at_k"):
        table.add_row(key, f"{report.aggregate[key]:.4f}")
    return table


@app.command()
def run(
    gold: Path = typer.Option(..., "--gold", help="Gold set JSONL."),
    runs: Path = typer.Option(..., "--runs", help="Retriever output JSONL."),
    k: int = typer.Option(5, "--k", help="Cutoff rank k (>= 1)."),
    out: Path | None = typer.Option(None, "--out", help="Write Markdown report here."),
    json_out: Path | None = typer.Option(None, "--json", help="Write JSON report here."),
    worst_n: int = typer.Option(5, "--worst-n", help="Rows in the worst-queries table."),
) -> None:
    """Audit a retrieval run and emit Markdown + JSON reports."""
    report = _load_inputs(gold, runs, k)
    console.print(_aggregate_table(report))
    if report.warnings:
        err_console.print(f"[yellow]{len(report.warnings)} warning(s)[/yellow]")
    if out is not None:
        write_markdown(report, out, worst_n=worst_n)
        console.print(f"Markdown report -> {out}")
    if json_out is not None:
        write_json(report, json_out)
        console.print(f"JSON report -> {json_out}")
    if out is None and json_out is None:
        console.print(to_markdown(report, worst_n=worst_n))


@app.command()
def gate(
    gold: Path = typer.Option(..., "--gold"),
    runs: Path = typer.Option(..., "--runs"),
    k: int = typer.Option(5, "--k"),
    min_recall: float | None = typer.Option(None, "--min-recall"),
    min_precision: float | None = typer.Option(None, "--min-precision"),
    min_mrr: float | None = typer.Option(None, "--min-mrr"),
    min_ndcg: float | None = typer.Option(None, "--min-ndcg"),
    min_hit: float | None = typer.Option(None, "--min-hit"),
) -> None:
    """Pass/fail a retrieval run against minimum thresholds (exit 1 on failure)."""
    report = _load_inputs(gold, runs, k)
    thresholds = GateThresholds(
        min_recall=min_recall,
        min_precision=min_precision,
        min_mrr=min_mrr,
        min_ndcg=min_ndcg,
        min_hit=min_hit,
    )
    result = evaluate_gate(report, thresholds)
    for check in result.checks:
        mark = "[green]PASS[/green]" if check.passed else "[red]FAIL[/red]"
        console.print(f"{mark} {check.metric} {check.value:.4f} (min {check.threshold:.4f})")
    if result.passed:
        console.print("[green]gate passed[/green]")
    else:
        err_console.print("[red]gate failed:[/red] " + "; ".join(result.failures))
        raise typer.Exit(code=1)


def _read_report(path: Path) -> AuditReport:
    try:
        return AuditReport.model_validate_json(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError) as exc:
        err_console.print(f"[red]error:[/red] cannot read report {path}: {exc}")
        raise typer.Exit(code=2) from exc


@app.command()
def compare(
    baseline: Path = typer.Option(..., "--baseline", help="Baseline audit JSON."),
    candidate: Path = typer.Option(..., "--candidate", help="Candidate audit JSON."),
    tolerance: float = typer.Option(0.0, "--tolerance", help="Allowed drop before flagging."),
) -> None:
    """Compare two audit JSON reports; exit 1 if any metric regressed beyond tolerance."""
    base = _read_report(baseline)
    cand = _read_report(candidate)
    try:
        result = compare_reports(base, cand, tolerance=tolerance)
    except ValueError as exc:
        err_console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    table = Table(title=f"Compare (tolerance={tolerance:.4f})")
    for col in ("metric", "baseline", "candidate", "delta", "status"):
        table.add_column(col, justify="right" if col != "metric" else "left")
    for d in result.deltas:
        status = "[red]REGRESSED[/red]" if d.regressed else "ok"
        table.add_row(
            d.metric, f"{d.baseline:.4f}", f"{d.candidate:.4f}", f"{d.delta:+.4f}", status
        )
    console.print(table)
    if result.regressed:
        err_console.print("[red]regression detected[/red]")
        raise typer.Exit(code=1)
    console.print("[green]no regression[/green]")


@app.command()
def explain(
    gold: Path = typer.Option(..., "--gold"),
    runs: Path = typer.Option(..., "--runs"),
    query_id: str = typer.Option(..., "--query-id", help="Query to drill into."),
    k: int = typer.Option(5, "--k"),
) -> None:
    """Drill into one query: expected vs returned chunks, ranks, and what was missed."""
    try:
        gold_items = load_gold(gold)
        run_items = load_runs(runs)
    except (FileNotFoundError, ValueError) as exc:
        err_console.print(f"[red]error:[/red] {exc}")
        raise typer.Exit(code=2) from exc

    gold_item = next((g for g in gold_items if g.query_id == query_id), None)
    if gold_item is None:
        err_console.print(f"[red]error:[/red] query_id '{query_id}' not found in gold")
        raise typer.Exit(code=2)

    relevant = set(gold_item.relevant_chunk_ids)
    run_item = next((r for r in run_items if r.query_id == query_id), None)
    retrieved_k = prepare(run_item.retrieved_chunk_ids, k) if run_item else []
    missed = sorted(relevant - set(retrieved_k))

    console.print(f"[bold]{query_id}[/bold]" + (f" — {gold_item.query}" if gold_item.query else ""))
    console.print(f"relevant (expected): {', '.join(sorted(relevant))}")
    if run_item is None:
        console.print("[yellow]no retriever output for this query[/yellow]")
    table = Table(title=f"Returned top-{k}")
    table.add_column("rank", justify="right")
    table.add_column("chunk_id")
    table.add_column("relevant?")
    for rank, chunk_id in enumerate(retrieved_k, start=1):
        hit = "[green]yes[/green]" if chunk_id in relevant else "no"
        table.add_row(str(rank), chunk_id, hit)
    console.print(table)
    console.print(f"missed: {', '.join(missed) if missed else '—'}")


if __name__ == "__main__":  # pragma: no cover
    app()
