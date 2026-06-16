"""Tests for the pure metrics engine.

Numbers are hand-derived in docs/metrics.md (worked examples A and B). Do not
change an expected value without re-deriving it there.
"""

import pytest

from ragaudit.metrics import (
    hit_at_k,
    mrr,
    ndcg_at_k,
    precision_at_k,
    prepare,
    recall_at_k,
    score_query,
)

# Worked example A
A_REL = {"c12", "c88"}
A_RET = ["c88", "c03", "c12", "c50", "c19"]
A_K = 5

# Worked example B (total miss, fewer than k retrieved)
B_REL = {"c5"}
B_RET = ["c1", "c2", "c3"]
B_K = 5

NDCG_A = 0.9197207891481876


# --- prepare (dedup + truncate) ---


def test_prepare_dedupes_preserving_first_occurrence_then_truncates():
    assert prepare(["a", "b", "a", "c", "d", "e"], 3) == ["a", "b", "c"]


def test_prepare_keeps_all_when_fewer_than_k():
    assert prepare(["a", "b"], 5) == ["a", "b"]


def test_prepare_rejects_k_below_one():
    with pytest.raises(ValueError):
        prepare(["a"], 0)


# --- recall@k ---


def test_recall_full_hit():
    assert recall_at_k(A_REL, prepare(A_RET, A_K)) == pytest.approx(1.0)


def test_recall_total_miss():
    assert recall_at_k(B_REL, prepare(B_RET, B_K)) == pytest.approx(0.0)


def test_recall_empty_relevant_is_zero():
    # defensive: gold guarantees |R| >= 1, but the guard must not divide by zero
    assert recall_at_k(set(), ["a"]) == 0.0


# --- precision@k (divides by k) ---


def test_precision_divides_by_k():
    assert precision_at_k(A_REL, prepare(A_RET, A_K), A_K) == pytest.approx(0.4)


def test_precision_total_miss():
    assert precision_at_k(B_REL, prepare(B_RET, B_K), B_K) == pytest.approx(0.0)


# --- MRR ---


def test_mrr_first_relevant_at_rank_one():
    assert mrr(A_REL, prepare(A_RET, A_K)) == pytest.approx(1.0)


def test_mrr_relevant_at_rank_three():
    assert mrr({"c12"}, prepare(A_RET, A_K)) == pytest.approx(1.0 / 3)


def test_mrr_no_relevant_is_zero():
    assert mrr(B_REL, prepare(B_RET, B_K)) == pytest.approx(0.0)


# --- nDCG@k ---


def test_ndcg_worked_example_a():
    assert ndcg_at_k(A_REL, prepare(A_RET, A_K), A_K) == pytest.approx(NDCG_A)


def test_ndcg_perfect_ranking_is_one():
    # both relevant chunks at ranks 1 and 2 => DCG == IDCG
    assert ndcg_at_k({"x", "y"}, ["x", "y", "z"], 5) == pytest.approx(1.0)


def test_ndcg_total_miss_is_zero():
    assert ndcg_at_k(B_REL, prepare(B_RET, B_K), B_K) == pytest.approx(0.0)


# --- hit@k ---


def test_hit_present():
    assert hit_at_k(A_REL, prepare(A_RET, A_K)) == 1


def test_hit_absent():
    assert hit_at_k(B_REL, prepare(B_RET, B_K)) == 0


# --- score_query (assembles QueryMetrics) ---


def test_score_query_example_a():
    qm = score_query("q_001", A_REL, A_RET, A_K)
    assert qm.query_id == "q_001"
    assert qm.recall_at_k == pytest.approx(1.0)
    assert qm.precision_at_k == pytest.approx(0.4)
    assert qm.mrr == pytest.approx(1.0)
    assert qm.ndcg_at_k == pytest.approx(NDCG_A)
    assert qm.hit_at_k == 1
    assert qm.missed_chunk_ids == []


def test_score_query_example_b_reports_missed_sorted():
    qm = score_query("q_002", B_REL, B_RET, B_K)
    assert qm.recall_at_k == 0.0
    assert qm.hit_at_k == 0
    assert qm.missed_chunk_ids == ["c5"]


def test_score_query_empty_retrieved_all_zero():
    qm = score_query("q_003", {"c1", "c2"}, [], 5)
    assert qm.recall_at_k == 0.0
    assert qm.precision_at_k == 0.0
    assert qm.mrr == 0.0
    assert qm.ndcg_at_k == 0.0
    assert qm.hit_at_k == 0
    assert qm.missed_chunk_ids == ["c1", "c2"]


def test_score_query_dedupes_retrieved():
    # duplicate relevant chunk must not earn double credit
    qm = score_query("q_004", {"a"}, ["a", "a", "a"], 5)
    assert qm.recall_at_k == pytest.approx(1.0)
    assert qm.precision_at_k == pytest.approx(1.0 / 5)
