"""Tests for the Pydantic data model layer."""

import pytest
from pydantic import ValidationError

from ragaudit.models import AuditReport, GoldItem, QueryMetrics, RunItem


def test_gold_item_minimal_has_optional_query_default_none():
    item = GoldItem(query_id="q_001", relevant_chunk_ids=["c_12"])
    assert item.query_id == "q_001"
    assert item.query is None
    assert item.relevant_chunk_ids == ["c_12"]


def test_gold_item_rejects_empty_relevant_chunk_ids():
    with pytest.raises(ValidationError):
        GoldItem(query_id="q_001", relevant_chunk_ids=[])


def test_run_item_allows_empty_retrieved():
    item = RunItem(query_id="q_001", retrieved_chunk_ids=[])
    assert item.retrieved_chunk_ids == []


def test_query_metrics_roundtrip():
    qm = QueryMetrics(
        query_id="q_001",
        recall_at_k=1.0,
        precision_at_k=0.4,
        mrr=1.0,
        ndcg_at_k=0.92,
        hit_at_k=1,
        missed_chunk_ids=[],
    )
    dumped = qm.model_dump()
    assert dumped["query_id"] == "q_001"
    assert dumped["hit_at_k"] == 1


def test_audit_report_nests_query_metrics():
    qm = QueryMetrics(
        query_id="q_001",
        recall_at_k=1.0,
        precision_at_k=0.4,
        mrr=1.0,
        ndcg_at_k=0.92,
        hit_at_k=1,
        missed_chunk_ids=[],
    )
    report = AuditReport(
        k=5,
        n_queries=1,
        aggregate={"recall_at_k": 1.0},
        per_query=[qm],
        warnings=[],
    )
    assert report.n_queries == 1
    assert report.per_query[0].query_id == "q_001"
    assert report.model_dump()["per_query"][0]["recall_at_k"] == 1.0
