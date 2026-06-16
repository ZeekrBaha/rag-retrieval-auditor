"""JSONL loaders for gold sets and retriever runs.

Parsing is line-oriented: blank lines are skipped, and any malformed JSON or
schema-invalid row raises a ``ValueError`` naming the offending line and file so
the user can fix the input directly.
"""

import json
from pathlib import Path

from pydantic import BaseModel, ValidationError

from ragaudit.models import GoldItem, RunItem


def _load_jsonl[T: BaseModel](path: Path, model: type[T]) -> list[T]:
    items: list[T] = []
    with path.open(encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            if not raw.strip():
                continue
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: line {line_no}: invalid JSON ({exc.msg})") from exc
            try:
                items.append(model.model_validate(data))
            except ValidationError as exc:
                raise ValueError(
                    f"{path}: line {line_no}: {exc.error_count()} validation error(s)"
                ) from exc
    return items


def load_gold(path: Path) -> list[GoldItem]:
    """Load a gold set (one ``GoldItem`` per non-blank line)."""
    return _load_jsonl(path, GoldItem)


def load_runs(path: Path) -> list[RunItem]:
    """Load retriever runs (one ``RunItem`` per non-blank line)."""
    return _load_jsonl(path, RunItem)
