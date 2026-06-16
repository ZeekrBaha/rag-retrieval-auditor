"""Tests for the CI gate: aggregate metrics vs minimum thresholds."""

import pytest

from ragaudit.aggregate import build_report
from ragaudit.gate import GateThresholds, evaluate_gate
from ragaudit.models import GoldItem, RunItem

GOLD = [
    GoldItem(query_id="q_001", relevant_chunk_ids=["c12", "c88"]),
    GoldItem(query_id="q_002", relevant_chunk_ids=["c5"]),
]
RUNS = [
    RunItem(query_id="q_001", retrieved_chunk_ids=["c88", "c03", "c12", "c50", "c19"]),
    RunItem(query_id="q_002", retrieved_chunk_ids=["c1", "c2", "c3"]),
]
# aggregate: recall 0.5, precision 0.2, mrr 0.5, ndcg ~0.4599, hit 0.5


def _report():
    return build_report(GOLD, RUNS, k=5)


def test_passes_when_all_thresholds_met():
    result = evaluate_gate(_report(), GateThresholds(min_recall=0.4, min_mrr=0.4))
    assert result.passed is True
    assert result.failures == []


def test_fails_when_a_threshold_unmet():
    result = evaluate_gate(_report(), GateThresholds(min_recall=0.8))
    assert result.passed is False
    assert any("recall" in f for f in result.failures)


def test_boundary_equal_passes():
    result = evaluate_gate(_report(), GateThresholds(min_recall=0.5))
    assert result.passed is True


def test_no_thresholds_passes_with_no_checks():
    result = evaluate_gate(_report(), GateThresholds())
    assert result.passed is True
    assert result.checks == []


def test_failure_message_includes_value_and_threshold():
    result = evaluate_gate(_report(), GateThresholds(min_precision=0.5))
    msg = result.failures[0]
    assert "0.2" in msg and "0.5" in msg


def test_gate_rejects_report_missing_metric_key():
    broken = _report().model_copy(update={"aggregate": {"recall_at_k": 0.5}})
    with pytest.raises(ValueError, match="incompatible report"):
        evaluate_gate(broken, GateThresholds(min_mrr=0.5))


def test_checks_cover_every_supplied_threshold():
    result = evaluate_gate(
        _report(),
        GateThresholds(min_recall=0.4, min_precision=0.1, min_mrr=0.4, min_ndcg=0.4, min_hit=0.4),
    )
    assert len(result.checks) == 5
    assert all(c.passed for c in result.checks)
