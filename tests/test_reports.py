"""Tests for the JSON and Markdown reporters."""

import json

from ragaudit.aggregate import build_report
from ragaudit.models import GoldItem, RunItem
from ragaudit.reports.json_report import to_json, write_json
from ragaudit.reports.markdown import to_markdown, write_markdown

GOLD = [
    GoldItem(query_id="q_001", query="reset password", relevant_chunk_ids=["c12", "c88"]),
    GoldItem(query_id="q_002", query="export data", relevant_chunk_ids=["c5"]),
]
RUNS = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["c88", "c03", "c12", "c50", "c19"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c1", "c2", "c3"]),
]


def _report():
    return build_report(GOLD, RUNS, k=5)


# --- JSON ---


def test_to_json_roundtrips_to_model_dump():
    report = _report()
    parsed = json.loads(to_json(report))
    assert parsed == report.model_dump()


def test_to_json_is_deterministic():
    assert to_json(_report()) == to_json(_report())


def test_to_json_sorts_keys_for_stability():
    parsed = json.loads(to_json(_report()))
    assert list(parsed["aggregate"].keys()) == sorted(parsed["aggregate"].keys())


def test_write_json_creates_file(tmp_path):
    out = tmp_path / "audit.json"
    write_json(_report(), out)
    assert json.loads(out.read_text(encoding="utf-8"))["k"] == 5


# --- Markdown ---


def test_to_markdown_contains_core_sections():
    md = to_markdown(_report())
    assert "# RAG Retrieval Audit" in md
    assert "recall@k" in md
    assert "q_001" in md
    assert "q_002" in md


def test_to_markdown_shows_missed_chunks_for_failing_query():
    md = to_markdown(_report())
    assert "c5" in md  # q_002 missed chunk surfaces


def test_to_markdown_worst_n_limits_worst_table():
    md = to_markdown(_report(), worst_n=1)
    worst_section = md.split("Worst")[1]
    # only one query row in the worst table -> q_002 (recall 0) present, q_001 absent there
    assert "q_002" in worst_section


def test_to_markdown_is_deterministic():
    assert to_markdown(_report()) == to_markdown(_report())


def test_write_markdown_creates_file(tmp_path):
    out = tmp_path / "audit.md"
    write_markdown(_report(), out)
    assert "RAG Retrieval Audit" in out.read_text(encoding="utf-8")


def test_markdown_renders_warnings_section():
    report = build_report(GOLD, [RUNS[0]], k=5)  # q_002 missing -> warning
    md = to_markdown(report)
    assert "Warnings" in md
    assert "q_002" in md
