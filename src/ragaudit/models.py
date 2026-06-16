"""Pydantic v2 data models for inputs (gold/runs) and outputs (metrics/report).

These are the typed boundary of the tool: loaders parse JSONL into ``GoldItem`` /
``RunItem``, the metrics engine emits ``QueryMetrics``, and the aggregator builds
an ``AuditReport`` that the reporters render.
"""

from pydantic import BaseModel, Field


class GoldItem(BaseModel):
    """One labeled query: its relevant chunk IDs (the ground truth)."""

    query_id: str
    query: str | None = None
    relevant_chunk_ids: list[str] = Field(min_length=1)


class RunItem(BaseModel):
    """One retriever output: the ranked chunk IDs returned for a query."""

    query_id: str
    retrieved_chunk_ids: list[str]


class QueryMetrics(BaseModel):
    """Per-query retrieval metrics at a fixed ``k``."""

    query_id: str
    recall_at_k: float
    precision_at_k: float
    mrr: float
    ndcg_at_k: float
    hit_at_k: int
    missed_chunk_ids: list[str]


class AuditReport(BaseModel):
    """Full audit: aggregate means, per-query detail, and data-quality warnings."""

    k: int
    n_queries: int
    aggregate: dict[str, float]
    per_query: list[QueryMetrics]
    warnings: list[str]
