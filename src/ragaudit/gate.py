"""CI gate: compare aggregate metrics against minimum thresholds.

Only thresholds the user actually sets are enforced; a metric passes its check
when its aggregate value is ``>=`` the threshold (boundary passes). The CLI maps
a failing gate to a non-zero exit code.
"""

from pydantic import BaseModel

from ragaudit.aggregate import validate_aggregate
from ragaudit.models import AuditReport

# threshold field -> aggregate metric key
_THRESHOLD_TO_METRIC = {
    "min_recall": "recall_at_k",
    "min_precision": "precision_at_k",
    "min_mrr": "mrr",
    "min_ndcg": "ndcg_at_k",
    "min_hit": "hit_at_k",
}


class GateThresholds(BaseModel):
    """Minimum acceptable aggregate values. Unset (``None``) thresholds are skipped."""

    min_recall: float | None = None
    min_precision: float | None = None
    min_mrr: float | None = None
    min_ndcg: float | None = None
    min_hit: float | None = None


class GateCheck(BaseModel):
    """One threshold check and its outcome."""

    metric: str
    value: float
    threshold: float
    passed: bool


class GateResult(BaseModel):
    """Overall gate outcome plus per-check detail and human-readable failures."""

    passed: bool
    checks: list[GateCheck]
    failures: list[str]


def evaluate_gate(report: AuditReport, thresholds: GateThresholds) -> GateResult:
    """Evaluate every supplied threshold against the report's aggregate metrics."""
    validate_aggregate(report.aggregate)
    checks: list[GateCheck] = []
    failures: list[str] = []

    for field, metric_key in _THRESHOLD_TO_METRIC.items():
        threshold = getattr(thresholds, field)
        if threshold is None:
            continue
        value = report.aggregate[metric_key]
        ok = value >= threshold
        checks.append(GateCheck(metric=metric_key, value=value, threshold=threshold, passed=ok))
        if not ok:
            failures.append(f"{metric_key} {value:.4f} below threshold {threshold:.4f}")

    return GateResult(passed=not failures, checks=checks, failures=failures)
