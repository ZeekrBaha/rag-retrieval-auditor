"""Tests for the aggregator: gold/run matching, warnings, mean aggregation."""

import pytest

from ragaudit.aggregate import build_report
from ragaudit.models import GoldItem, RunItem

# Worked examples A + B from docs/metrics.md
GOLD = [
    GoldItem(query_id="q_001", relevant_chunk_ids=["c12", "c88"]),
    GoldItem(query_id="q_002", relevant_chunk_ids=["c5"]),
]
RUNS = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["c88", "c03", "c12", "c50", "c19"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c1", "c2", "c3"]),
]


def test_aggregate_means_match_worked_examples():
    report = build_report(GOLD, RUNS, k=5)
    agg = report.aggregate
    assert agg["recall_at_k"] == pytest.approx(0.5)
    assert agg["precision_at_k"] == pytest.approx(0.2)
    assert agg["mrr"] == pytest.approx(0.5)
    assert agg["ndcg_at_k"] == pytest.approx(0.4598603945740938)
    assert agg["hit_at_k"] == pytest.approx(0.5)


def test_report_shape_clean_inputs():
    report = build_report(GOLD, RUNS, k=5)
    assert report.k == 5
    assert report.n_queries == 2
    assert report.warnings == []
    assert [q.query_id for q in report.per_query] == ["q_001", "q_002"]


def test_per_query_order_follows_gold_order():
    report = build_report(list(reversed(GOLD)), RUNS, k=5)
    assert [q.query_id for q in report.per_query] == ["q_002", "q_001"]


def test_gold_query_missing_from_runs_scores_zero_and_warns():
    report = build_report(GOLD, [RUNS[0]], k=5)  # q_002 has no run
    q2 = next(q for q in report.per_query if q.query_id == "q_002")
    assert q2.recall_at_k == 0.0
    assert q2.hit_at_k == 0
    assert q2.missed_chunk_ids == ["c5"]
    assert any("q_002" in w and "missing from runs" in w for w in report.warnings)


def test_run_query_missing_from_gold_is_excluded_and_warns():
    extra = RunItem(query_id="q_999", retrieved_chunk_ids=["c1"])
    report = build_report(GOLD, [*RUNS, extra], k=5)
    assert report.n_queries == 2
    assert all(q.query_id != "q_999" for q in report.per_query)
    assert any("q_999" in w and "missing from gold" in w for w in report.warnings)


def test_duplicate_query_id_in_runs_warns_and_keeps_last():
    dup = RunItem(query_id="q_001", retrieved_chunk_ids=[])  # later duplicate
    report = build_report([GOLD[0]], [RUNS[0], dup], k=5)
    q1 = report.per_query[0]
    assert q1.recall_at_k == 0.0  # last (empty) run wins
    assert any("duplicate" in w and "q_001" in w for w in report.warnings)


def test_duplicate_query_id_in_gold_warns_and_keeps_last():
    dup = GoldItem(query_id="q_001", relevant_chunk_ids=["c12"])
    report = build_report([GOLD[0], dup], [RUNS[0]], k=5)
    assert report.n_queries == 1
    assert any("duplicate" in w and "q_001" in w for w in report.warnings)


def test_empty_gold_yields_zero_queries_and_warns():
    report = build_report([], RUNS, k=5)
    assert report.n_queries == 0
    assert report.aggregate["recall_at_k"] == 0.0
    assert any("no gold" in w.lower() for w in report.warnings)


def test_rejects_k_below_one():
    with pytest.raises(ValueError):
        build_report(GOLD, RUNS, k=0)


def test_deterministic_same_inputs_same_report():
    r1 = build_report(GOLD, RUNS, k=5)
    r2 = build_report(GOLD, RUNS, k=5)
    assert r1.model_dump() == r2.model_dump()
