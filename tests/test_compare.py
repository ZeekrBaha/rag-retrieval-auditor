"""Tests for run-to-run regression comparison."""

import pytest

from ragaudit.aggregate import build_report
from ragaudit.compare import compare_reports
from ragaudit.models import GoldItem, RunItem

GOLD = [
    GoldItem(query_id="q_001", relevant_chunk_ids=["c12", "c88"]),
    GoldItem(query_id="q_002", relevant_chunk_ids=["c5"]),
]
RUNS_BASE = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["c88", "c03", "c12", "c50", "c19"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c1", "c2", "c3"]),
]  # recall 0.5
RUNS_WORSE = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["x", "y", "z"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c1", "c2", "c3"]),
]  # recall 0.0
RUNS_BETTER = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["c12", "c88"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c5"]),
]  # recall 1.0


def _r(runs):
    return build_report(GOLD, runs, k=5)


def test_identical_reports_no_regression():
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_BASE))
    assert result.regressed is False
    assert all(d.delta == 0.0 for d in result.deltas)


def test_worse_candidate_flags_regression():
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_WORSE))
    assert result.regressed is True
    assert any(d.metric == "recall_at_k" and d.regressed for d in result.deltas)


def test_better_candidate_not_regression_positive_delta():
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_BETTER))
    assert result.regressed is False
    recall = next(d for d in result.deltas if d.metric == "recall_at_k")
    assert recall.delta > 0


def test_tolerance_absorbs_small_drop():
    # recall drops 0.5; a generous tolerance should not flag it
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_WORSE), tolerance=0.6)
    assert result.regressed is False


def test_tolerance_boundary_drop_equal_to_tolerance_not_regression():
    # drop of exactly 0.5 with tolerance 0.5 -> not a regression (delta == -tolerance)
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_WORSE), tolerance=0.5)
    recall = next(d for d in result.deltas if d.metric == "recall_at_k")
    assert recall.regressed is False


def test_compare_rejects_report_missing_metric_key():
    base = _r(RUNS_BASE)
    broken = base.model_copy(update={"aggregate": {"recall_at_k": 0.5}})
    with pytest.raises(ValueError, match="incompatible report"):
        compare_reports(base, broken)


def test_deltas_cover_all_five_metrics():
    result = compare_reports(_r(RUNS_BASE), _r(RUNS_WORSE))
    assert {d.metric for d in result.deltas} == {
        "recall_at_k",
        "precision_at_k",
        "mrr",
        "ndcg_at_k",
        "hit_at_k",
    }
