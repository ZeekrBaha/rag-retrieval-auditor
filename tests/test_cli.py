"""End-to-end CLI tests via Typer's CliRunner against the bundled examples."""

from pathlib import Path

from typer.testing import CliRunner

from ragaudit.aggregate import build_report
from ragaudit.cli import app
from ragaudit.io import load_gold, load_runs
from ragaudit.reports.json_report import write_json

runner = CliRunner()

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
GOLD = str(EXAMPLES / "gold.jsonl")
RUNS = str(EXAMPLES / "runs.jsonl")
RUNS_REGRESSED = str(EXAMPLES / "runs_regressed.jsonl")


def test_help_lists_commands():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in ("run", "gate", "compare", "explain"):
        assert cmd in result.stdout


def test_run_writes_markdown_and_json(tmp_path):
    out_md = tmp_path / "audit.md"
    out_json = tmp_path / "audit.json"
    result = runner.invoke(
        app,
        [
            "run",
            "--gold",
            GOLD,
            "--runs",
            RUNS,
            "--k",
            "5",
            "--out",
            str(out_md),
            "--json",
            str(out_json),
        ],
    )
    assert result.exit_code == 0
    assert out_md.exists() and "RAG Retrieval Audit" in out_md.read_text()
    assert out_json.exists()


def test_run_prints_markdown_to_stdout_when_no_output_paths():
    result = runner.invoke(app, ["run", "--gold", GOLD, "--runs", RUNS, "--k", "5"])
    assert result.exit_code == 0
    assert "RAG Retrieval Audit" in result.stdout


def test_run_reports_warning_count_on_mismatch(tmp_path):
    gold = tmp_path / "g.jsonl"
    runs = tmp_path / "r.jsonl"
    gold.write_text('{"query_id": "q_x", "relevant_chunk_ids": ["c_1"]}\n', encoding="utf-8")
    runs.write_text('{"query_id": "q_y", "retrieved_chunk_ids": ["c_1"]}\n', encoding="utf-8")
    result = runner.invoke(app, ["run", "--gold", str(gold), "--runs", str(runs), "--k", "5"])
    assert result.exit_code == 0
    assert "warning" in result.stdout.lower()


def test_run_missing_file_exits_nonzero(tmp_path):
    result = runner.invoke(
        app, ["run", "--gold", str(tmp_path / "nope.jsonl"), "--runs", RUNS, "--k", "5"]
    )
    assert result.exit_code != 0


def test_gate_passes_with_lenient_thresholds():
    result = runner.invoke(
        app, ["gate", "--gold", GOLD, "--runs", RUNS, "--k", "5", "--min-recall", "0.3"]
    )
    assert result.exit_code == 0


def test_gate_fails_with_strict_threshold():
    result = runner.invoke(
        app, ["gate", "--gold", GOLD, "--runs", RUNS, "--k", "5", "--min-recall", "0.99"]
    )
    assert result.exit_code == 1


def test_compare_flags_regression(tmp_path):
    base = tmp_path / "base.json"
    cand = tmp_path / "cand.json"
    write_json(
        build_report(load_gold(EXAMPLES / "gold.jsonl"), load_runs(EXAMPLES / "runs.jsonl"), 5),
        base,
    )
    write_json(
        build_report(
            load_gold(EXAMPLES / "gold.jsonl"), load_runs(EXAMPLES / "runs_regressed.jsonl"), 5
        ),
        cand,
    )
    result = runner.invoke(app, ["compare", "--baseline", str(base), "--candidate", str(cand)])
    assert result.exit_code == 1
    assert "regress" in result.stdout.lower()


def test_compare_no_regression_identical(tmp_path):
    base = tmp_path / "base.json"
    write_json(
        build_report(load_gold(EXAMPLES / "gold.jsonl"), load_runs(EXAMPLES / "runs.jsonl"), 5),
        base,
    )
    result = runner.invoke(app, ["compare", "--baseline", str(base), "--candidate", str(base)])
    assert result.exit_code == 0


def test_explain_shows_relevant_and_missed():
    result = runner.invoke(
        app, ["explain", "--gold", GOLD, "--runs", RUNS, "--k", "5", "--query-id", "q_005"]
    )
    assert result.exit_code == 0
    assert "c_62" in result.stdout  # the missed relevant chunk for q_005


def test_explain_unknown_query_exits_nonzero():
    result = runner.invoke(
        app, ["explain", "--gold", GOLD, "--runs", RUNS, "--k", "5", "--query-id", "nope"]
    )
    assert result.exit_code != 0


def test_explain_missing_gold_file_exits_nonzero(tmp_path):
    result = runner.invoke(
        app,
        [
            "explain",
            "--gold",
            str(tmp_path / "no.jsonl"),
            "--runs",
            RUNS,
            "--k",
            "5",
            "--query-id",
            "q_001",
        ],
    )
    assert result.exit_code != 0


def test_explain_query_with_no_run_output(tmp_path):
    gold = tmp_path / "g.jsonl"
    runs = tmp_path / "r.jsonl"
    gold.write_text('{"query_id": "q_x", "relevant_chunk_ids": ["c_1"]}\n', encoding="utf-8")
    runs.write_text("", encoding="utf-8")  # no run for q_x
    result = runner.invoke(
        app, ["explain", "--gold", str(gold), "--runs", str(runs), "--k", "5", "--query-id", "q_x"]
    )
    assert result.exit_code == 0
    assert "no retriever output" in result.stdout.lower()


def test_compare_incompatible_report_schema_exits_cleanly(tmp_path):
    good = tmp_path / "good.json"
    broken = tmp_path / "broken.json"
    write_json(
        build_report(load_gold(EXAMPLES / "gold.jsonl"), load_runs(EXAMPLES / "runs.jsonl"), 5),
        good,
    )
    # valid AuditReport shape but aggregate is missing metric keys
    broken.write_text(
        '{"k": 5, "n_queries": 1, "aggregate": {"recall_at_k": 0.5},'
        ' "per_query": [], "warnings": []}',
        encoding="utf-8",
    )
    result = runner.invoke(app, ["compare", "--baseline", str(good), "--candidate", str(broken)])
    assert result.exit_code != 0
    assert "incompatible" in result.stdout.lower() + result.output.lower()


def test_compare_missing_baseline_file_exits_nonzero(tmp_path):
    result = runner.invoke(
        app,
        [
            "compare",
            "--baseline",
            str(tmp_path / "no.json"),
            "--candidate",
            str(tmp_path / "no.json"),
        ],
    )
    assert result.exit_code != 0
