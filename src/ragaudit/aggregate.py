"""Aggregator: match gold to runs, score every query, build an ``AuditReport``.

This layer owns all gold/run reconciliation — duplicate IDs, queries present in
one side but not the other — turning every mismatch into a structured warning
rather than a crash (constitution rule 5). Scoring itself is delegated to the
pure :mod:`ragaudit.metrics` engine.
"""

from ragaudit.metrics import score_query
from ragaudit.models import AuditReport, GoldItem, QueryMetrics, RunItem

#: The five aggregate metric keys every report carries. Consumers (gate, compare)
#: validate against this so a foreign/older report schema fails loudly, not with a
#: raw ``KeyError``.
METRIC_KEYS = ("recall_at_k", "precision_at_k", "mrr", "ndcg_at_k", "hit_at_k")
_METRIC_KEYS = METRIC_KEYS  # backwards-compatible internal alias


def validate_aggregate(aggregate: dict[str, float]) -> None:
    """Raise ``ValueError`` if ``aggregate`` is missing any required metric key."""
    missing = [key for key in METRIC_KEYS if key not in aggregate]
    if missing:
        raise ValueError(f"incompatible report: aggregate missing metric(s) {', '.join(missing)}")


def build_report(gold: list[GoldItem], runs: list[RunItem], k: int) -> AuditReport:
    """Score each gold query against its retriever run and aggregate the means.

    Raises ``ValueError`` if ``k < 1``. Never raises on data mismatches — those
    become entries in ``report.warnings``.
    """
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")

    warnings: list[str] = []

    # Build run lookup; last duplicate wins, every duplicate warned.
    run_map: dict[str, list[str]] = {}
    for run in runs:
        if run.query_id in run_map:
            warnings.append(f"duplicate query_id '{run.query_id}' in runs; keeping last occurrence")
        run_map[run.query_id] = run.retrieved_chunk_ids

    # Build gold lookup preserving first-appearance order; last value wins.
    gold_map: dict[str, GoldItem] = {}
    for item in gold:
        if item.query_id in gold_map:
            warnings.append(
                f"duplicate query_id '{item.query_id}' in gold; keeping last occurrence"
            )
        gold_map[item.query_id] = item

    if not gold_map:
        warnings.append("no gold queries provided; report is empty")

    # Score each gold query in gold order.
    per_query: list[QueryMetrics] = []
    for query_id, item in gold_map.items():
        relevant = set(item.relevant_chunk_ids)
        if query_id in run_map:
            retrieved = run_map[query_id]
        else:
            retrieved = []
            warnings.append(
                f"query '{query_id}' in gold but missing from runs; scored as zero retrieval"
            )
        per_query.append(score_query(query_id, relevant, retrieved, k))

    # Warn on runs that have no ground truth (excluded from metrics).
    for query_id in run_map:
        if query_id not in gold_map:
            warnings.append(
                f"query '{query_id}' in runs but missing from gold; excluded (no ground truth)"
            )

    aggregate = _aggregate_means(per_query)

    return AuditReport(
        k=k,
        n_queries=len(per_query),
        aggregate=aggregate,
        per_query=per_query,
        warnings=warnings,
    )


def _aggregate_means(per_query: list[QueryMetrics]) -> dict[str, float]:
    """Mean of each metric across queries; all zeros when there are no queries."""
    if not per_query:
        return {key: 0.0 for key in _METRIC_KEYS}
    n = len(per_query)
    return {
        "recall_at_k": sum(q.recall_at_k for q in per_query) / n,
        "precision_at_k": sum(q.precision_at_k for q in per_query) / n,
        "mrr": sum(q.mrr for q in per_query) / n,
        "ndcg_at_k": sum(q.ndcg_at_k for q in per_query) / n,
        "hit_at_k": sum(q.hit_at_k for q in per_query) / n,
    }
