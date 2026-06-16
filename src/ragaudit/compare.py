"""Run-to-run regression comparison on aggregate metrics.

All five metrics are higher-is-better, so a *drop* beyond ``tolerance`` is a
regression: ``candidate - baseline < -tolerance``. With the default tolerance of
0.0, any drop counts. A drop exactly equal to the tolerance is allowed.
"""

from pydantic import BaseModel

from ragaudit.models import AuditReport

_METRIC_KEYS = ("recall_at_k", "precision_at_k", "mrr", "ndcg_at_k", "hit_at_k")


class MetricDelta(BaseModel):
    """Change in one aggregate metric from baseline to candidate."""

    metric: str
    baseline: float
    candidate: float
    delta: float
    regressed: bool


class CompareResult(BaseModel):
    """Overall regression verdict plus per-metric deltas."""

    regressed: bool
    tolerance: float
    deltas: list[MetricDelta]


def compare_reports(
    baseline: AuditReport, candidate: AuditReport, tolerance: float = 0.0
) -> CompareResult:
    """Diff candidate against baseline; flag any metric that dropped beyond tolerance."""
    deltas: list[MetricDelta] = []
    for metric in _METRIC_KEYS:
        base_val = baseline.aggregate[metric]
        cand_val = candidate.aggregate[metric]
        delta = cand_val - base_val
        regressed = delta < -tolerance
        deltas.append(
            MetricDelta(
                metric=metric,
                baseline=base_val,
                candidate=cand_val,
                delta=delta,
                regressed=regressed,
            )
        )
    return CompareResult(
        regressed=any(d.regressed for d in deltas),
        tolerance=tolerance,
        deltas=deltas,
    )
