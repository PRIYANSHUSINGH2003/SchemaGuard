from __future__ import annotations

import importlib.util

import pandas as pd
import pytest

from schemaguard_engine import sampler
from schemaguard_engine.sampler import sample_source


def make_frame(rows: int = 137) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "row_id": range(rows),
            "category": [f"group-{index % 7}" for index in range(rows)],
            "amount": [index * 1.25 for index in range(rows)],
        }
    )


def test_dataframe_sampling_is_deterministic_and_reports_true_count() -> None:
    frame = make_frame()

    first, first_count = sample_source(frame, n=19, random_state=7)
    second, second_count = sample_source(frame, n=19, random_state=7)

    pd.testing.assert_frame_equal(first, second)
    assert first_count == second_count == len(frame)
    assert len(first) == 19
    assert first["row_id"].is_unique


def test_dataframe_request_larger_than_source_returns_all_rows() -> None:
    frame = make_frame(12)

    sampled, row_count = sample_source(frame, n=100)

    pd.testing.assert_frame_equal(sampled, frame)
    assert row_count == 12


def test_csv_pandas_fallback_is_deterministic_and_counts_all_rows(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "synthetic.csv"
    expected = make_frame()
    expected.to_csv(source, index=False)
    monkeypatch.setattr(sampler, "_get_duckdb", lambda: None)

    first, first_count = sample_source(source, n=23, random_state=123)
    second, second_count = sample_source(source, n=23, random_state=123)

    pd.testing.assert_frame_equal(first, second)
    assert first_count == second_count == len(expected)
    assert len(first) == 23
    assert first["row_id"].is_unique
    assert set(first["row_id"]).issubset(set(expected["row_id"]))


def test_csv_fallback_handles_header_only_file(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "empty.csv"
    source.write_text("row_id,category\n", encoding="utf-8")
    monkeypatch.setattr(sampler, "_get_duckdb", lambda: None)

    sampled, row_count = sample_source(source, n=10)

    assert row_count == 0
    assert sampled.empty
    assert list(sampled.columns) == ["row_id", "category"]


def test_parquet_pandas_fallback_is_deterministic_and_counts_all_rows(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parquet_engine = next(
        (
            engine
            for engine, module in (("pyarrow", "pyarrow"), ("fastparquet", "fastparquet"))
            if importlib.util.find_spec(module)
        ),
        None,
    )
    if parquet_engine is None:
        pytest.skip("Parquet fallback test requires pyarrow or fastparquet")

    source = tmp_path / "synthetic.parquet"
    expected = make_frame(91)
    expected.to_parquet(source, index=False, engine=parquet_engine)
    monkeypatch.setattr(sampler, "_get_duckdb", lambda: None)

    first, first_count = sample_source(source, n=17, random_state=11)
    second, second_count = sample_source(source, n=17, random_state=11)

    pd.testing.assert_frame_equal(first, second)
    assert first_count == second_count == len(expected)
    assert len(first) == 17
    assert first["row_id"].is_unique
    assert set(first["row_id"]).issubset(set(expected["row_id"]))


@pytest.mark.skipif(importlib.util.find_spec("duckdb") is None, reason="DuckDB is optional")
def test_duckdb_path_is_deterministic_and_counts_all_rows(tmp_path) -> None:
    source = tmp_path / "duckdb.csv"
    expected = make_frame(151)
    expected.to_csv(source, index=False)

    first, first_count = sample_source(source, n=21, random_state=9)
    second, second_count = sample_source(source, n=21, random_state=9)

    pd.testing.assert_frame_equal(first, second)
    assert first_count == second_count == len(expected)
    assert len(first) == 21
