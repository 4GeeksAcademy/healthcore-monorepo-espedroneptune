"""Synthetic-file tests for the data-cleaning CLI."""

from __future__ import annotations

import sys
import importlib.util
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")

_SCRIPT_PATH = Path(__file__).with_name("pandas_clean.py")
_SPEC = importlib.util.spec_from_file_location("pandas_clean", _SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
pandas_clean = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pandas_clean)


def test_pandas_clean_cli_reports_safe_error_for_malformed_csv(tmp_path, monkeypatch, capsys):
    synthetic_private_csv = tmp_path / "PAT-ABC123-malformed.csv"
    synthetic_private_csv.write_text('name,value\n"unterminated,1\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pandas_clean.py", str(synthetic_private_csv)])

    assert pandas_clean.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Could not clean CSV." in captured.err
    assert str(synthetic_private_csv) not in captured.err
    assert "PAT-ABC123" not in captured.err


def test_pandas_clean_cli_preserves_successful_output(tmp_path, monkeypatch, capsys):
    synthetic_csv = tmp_path / "synthetic-clean-data.csv"
    synthetic_csv.write_text(" Name ,Value,Empty\nSyntheticName,1,\nSyntheticName,1,\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pandas_clean.py", str(synthetic_csv)])

    assert pandas_clean.main() == 0
    output = capsys.readouterr().out
    assert "df_shape (2, 3)" in output
    assert "df_shape_after_drop_all_null_cols (2, 2)" in output
    assert "df_columns ['name', 'value']" in output
    assert "rows_dropped_duplicates 1" in output
    assert "df_head_shape (1, 2)" in output
    assert "SyntheticName" not in output