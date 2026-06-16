"""Markdown reporter (Jinja2 template).

Renders an ``AuditReport`` to a human-readable audit: aggregate table, a
worst-queries drill-down (lowest recall first), full per-query detail, and any
data-quality warnings. Output is deterministic for a given report.
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ragaudit.models import AuditReport, QueryMetrics

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(enabled_extensions=()),
    trim_blocks=True,
    lstrip_blocks=True,
    keep_trailing_newline=True,
)


def _worst(per_query: list[QueryMetrics], worst_n: int) -> list[QueryMetrics]:
    """Queries ranked worst-first by (recall, nDCG, MRR), ties broken by id."""
    ranked = sorted(
        per_query,
        key=lambda q: (q.recall_at_k, q.ndcg_at_k, q.mrr, q.query_id),
    )
    return ranked[:worst_n]


def to_markdown(report: AuditReport, worst_n: int = 5) -> str:
    """Render the audit report to a Markdown string."""
    template = _env.get_template("audit.md.j2")
    return template.render(report=report, worst=_worst(report.per_query, worst_n))


def write_markdown(report: AuditReport, path: Path, worst_n: int = 5) -> None:
    """Write the Markdown report to ``path`` (UTF-8)."""
    path.write_text(to_markdown(report, worst_n=worst_n), encoding="utf-8")
