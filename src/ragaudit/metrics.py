"""Pure, deterministic retrieval metrics over chunk IDs (binary relevance).

Every function here is a pure function of its inputs — no I/O, no randomness, no
global state — so the same inputs always yield byte-identical results. Formulas
and worked examples live in ``docs/metrics.md``; the tests pin those numbers.

Convention: all metrics are computed over the top-``k`` of the retrieved list
*after* deduplication (see :func:`prepare`). MRR is likewise k-scoped for
consistency with the rest of the @k metrics.
"""

from math import log2

from ragaudit.models import QueryMetrics


def prepare(retrieved: list[str], k: int) -> list[str]:
    """Dedupe ``retrieved`` preserving first occurrence, then take the top ``k``.

    A retriever that emits the same chunk twice gets no extra credit.
    Raises ``ValueError`` if ``k < 1``.
    """
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    seen: set[str] = set()
    deduped: list[str] = []
    for chunk_id in retrieved:
        if chunk_id not in seen:
            seen.add(chunk_id)
            deduped.append(chunk_id)
    return deduped[:k]


def recall_at_k(relevant: set[str], retrieved_k: list[str]) -> float:
    """|hits| / |relevant|. ``relevant`` is guaranteed non-empty by the gold model."""
    if not relevant:
        return 0.0
    hits = len(set(retrieved_k) & relevant)
    return hits / len(relevant)


def precision_at_k(relevant: set[str], retrieved_k: list[str], k: int) -> float:
    """|hits| / k. Denominator is ``k`` (not len(retrieved)) by convention."""
    hits = len(set(retrieved_k) & relevant)
    return hits / k


def hit_at_k(relevant: set[str], retrieved_k: list[str]) -> int:
    """1 if any relevant chunk is in the top-k, else 0."""
    return 1 if set(retrieved_k) & relevant else 0


def mrr(relevant: set[str], retrieved_k: list[str]) -> float:
    """Reciprocal rank of the first relevant chunk in the top-k; 0 if none."""
    for rank, chunk_id in enumerate(retrieved_k, start=1):
        if chunk_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(relevant: set[str], retrieved_k: list[str], k: int) -> float:
    """Binary-relevance nDCG@k = DCG@k / IDCG@k; 0 when DCG is 0."""
    dcg = sum(
        1.0 / log2(rank + 1)
        for rank, chunk_id in enumerate(retrieved_k, start=1)
        if chunk_id in relevant
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg if idcg > 0 else 0.0


def score_query(query_id: str, relevant: set[str], retrieved: list[str], k: int) -> QueryMetrics:
    """Assemble all per-query metrics into a :class:`QueryMetrics`."""
    retrieved_k = prepare(retrieved, k)
    missed = sorted(relevant - set(retrieved_k))
    return QueryMetrics(
        query_id=query_id,
        recall_at_k=recall_at_k(relevant, retrieved_k),
        precision_at_k=precision_at_k(relevant, retrieved_k, k),
        mrr=mrr(relevant, retrieved_k),
        ndcg_at_k=ndcg_at_k(relevant, retrieved_k, k),
        hit_at_k=hit_at_k(relevant, retrieved_k),
        missed_chunk_ids=missed,
    )
