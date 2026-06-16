"""Deterministic JSON reporter.

Keys are sorted so the same ``AuditReport`` always serializes to byte-identical
JSON — that stability is what makes the JSON report a reliable CI artifact and
the input to ``ragaudit compare``.
"""

import json
from pathlib import Path

from ragaudit.models import AuditReport


def to_json(report: AuditReport) -> str:
    """Serialize an ``AuditReport`` to stable, sorted, indented JSON (no trailing newline)."""
    return json.dumps(report.model_dump(), indent=2, sort_keys=True, ensure_ascii=False)


def write_json(report: AuditReport, path: Path) -> None:
    """Write the JSON report to ``path`` (UTF-8, trailing newline)."""
    path.write_text(to_json(report) + "\n", encoding="utf-8")
