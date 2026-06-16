"""Tests for JSONL loaders."""

import pytest

from ragaudit.io import load_gold, load_runs


def _write(path, lines):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_load_gold_parses_valid_jsonl(tmp_path):
    p = _write(
        tmp_path / "gold.jsonl",
        [
            '{"query_id": "q_001", "query": "reset password",'
            ' "relevant_chunk_ids": ["c_12", "c_88"]}',
            '{"query_id": "q_002", "relevant_chunk_ids": ["c_5"]}',
        ],
    )
    items = load_gold(p)
    assert len(items) == 2
    assert items[0].query == "reset password"
    assert items[1].query is None
    assert items[1].relevant_chunk_ids == ["c_5"]


def test_load_gold_skips_blank_lines(tmp_path):
    p = _write(
        tmp_path / "gold.jsonl",
        [
            '{"query_id": "q_001", "relevant_chunk_ids": ["c_1"]}',
            "",
            "   ",
            '{"query_id": "q_002", "relevant_chunk_ids": ["c_2"]}',
        ],
    )
    assert len(load_gold(p)) == 2


def test_load_gold_malformed_json_reports_line_number(tmp_path):
    p = _write(
        tmp_path / "gold.jsonl",
        [
            '{"query_id": "q_001", "relevant_chunk_ids": ["c_1"]}',
            "{not valid json}",
        ],
    )
    with pytest.raises(ValueError) as exc:
        load_gold(p)
    assert "line 2" in str(exc.value)


def test_load_gold_validation_error_reports_line_number(tmp_path):
    p = _write(
        tmp_path / "gold.jsonl",
        ['{"query_id": "q_001", "relevant_chunk_ids": []}'],  # empty -> invalid
    )
    with pytest.raises(ValueError) as exc:
        load_gold(p)
    assert "line 1" in str(exc.value)


def test_load_runs_parses_and_allows_empty_retrieved(tmp_path):
    p = _write(
        tmp_path / "runs.jsonl",
        [
            '{"query_id": "q_001", "retrieved_chunk_ids": ["c_88", "c_12"]}',
            '{"query_id": "q_002", "retrieved_chunk_ids": []}',
        ],
    )
    items = load_runs(p)
    assert len(items) == 2
    assert items[1].retrieved_chunk_ids == []


def test_load_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_gold(tmp_path / "nope.jsonl")
