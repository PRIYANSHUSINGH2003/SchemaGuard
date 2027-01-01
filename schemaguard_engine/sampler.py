"""Deterministic, bounded-memory sampling for common tabular data sources.

DuckDB is used when installed because it can scan supported file formats and
perform reservoir sampling without materializing the complete source in Python.
The pandas fallback streams CSV and line-delimited JSON. Pandas does not expose
chunk iteration for Parquet (or ordinary JSON arrays), so those formats are read
into memory in the fallback path.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Iterator
from numbers import Integral
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_CHUNK_SIZE = 100_000
_SUPPORTED_SUFFIXES = {".csv", ".parquet", ".json"}


def _get_duckdb() -> Any | None:
    """Return the optional DuckDB module, or ``None`` when it is unavailable."""
    try:
        import duckdb
    except ImportError:
        return None
    return duckdb


def _validate_n(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, Integral):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be greater than or equal to 0")
    return int(n)


def _validate_random_state(random_state: int | None) -> int | None:
    if random_state is None:
        return None
    if isinstance(random_state, bool) or not isinstance(random_state, Integral):
        raise TypeError("random_state must be an integer or None")
    if not 0 <= random_state <= 2**32 - 1:
        raise ValueError("random_state must be between 0 and 2**32 - 1")
    return int(random_state)


def _normalize_nested_json_values(frame: pd.DataFrame) -> pd.DataFrame:
    """Represent nested JSON cells as stable JSON strings in tabular samples."""
    normalized = frame.copy()
    for column in normalized.columns:
        if pd.api.types.is_object_dtype(normalized[column].dtype):
            normalized[column] = normalized[column].map(
                lambda value: json.dumps(
                    value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                )
                if isinstance(value, (dict, list))
                else value
            )
    return normalized


def _resolve_source_path(source: str | os.PathLike[str]) -> Path:
    path = Path(source).expanduser()
    if not path.exists():
        raise FileNotFoundError(path)
    if not path.is_file():
        raise ValueError(f"source must be a file, got: {path}")
    suffix = path.suffix.lower()
    if suffix not in _SUPPORTED_SUFFIXES:
        supported = ", ".join(sorted(_SUPPORTED_SUFFIXES))
        raise ValueError(f"unsupported file type {suffix!r}; expected one of: {supported}")
    return path.resolve()


def _duckdb_scan_expression(path: Path) -> str:
    """Build a DuckDB table-function expression for a validated local path."""
    suffix = path.suffix.lower()
    functions = {
        ".csv": "read_csv_auto",
        ".parquet": "read_parquet",
        ".json": "read_json_auto",
    }
    # SQL string literals escape a single quote by doubling it. The path is
    # never interpolated as an identifier or arbitrary SQL fragment.
    escaped_path = str(path).replace("'", "''")
    return f"{functions[suffix]}('{escaped_path}')"


def _sample_with_duckdb(
    duckdb: Any,
    path: Path,
    n: int,
    random_state: int | None,
) -> tuple[pd.DataFrame, int]:
    connection = duckdb.connect(database=":memory:")
    scan = _duckdb_scan_expression(path)
    try:
        row_count_result = connection.execute(f"SELECT COUNT(*) FROM {scan}").fetchone()
        if row_count_result is None:
            raise RuntimeError("DuckDB did not return a row count")
        row_count = int(row_count_result[0])

        if n == 0:
            sample_sql = f"SELECT * FROM {scan} LIMIT 0"
        else:
            repeatable = (
                f" REPEATABLE ({random_state})" if random_state is not None else ""
            )
            sample_sql = (
                f"SELECT * FROM {scan} "
                f"USING SAMPLE reservoir({n} ROWS){repeatable}"
            )
        sampled = connection.execute(sample_sql).fetchdf()
        return sampled, row_count
    finally:
        connection.close()


def _reservoir_from_chunks(
    chunks: Iterable[pd.DataFrame],
    n: int,
    random_state: int | None,
) -> tuple[pd.DataFrame, int]:
    """Apply Algorithm R to a stream of DataFrame chunks."""
    rng = np.random.default_rng(random_state)
    reservoir: list[tuple[Any, ...]] = []
    columns: pd.Index | None = None
    seen = 0

    for chunk in chunks:
        if columns is None:
            columns = chunk.columns
        for row in chunk.itertuples(index=False, name=None):
            if seen < n:
                reservoir.append(row)
            elif n:
                replacement_index = int(rng.integers(0, seen + 1))
                if replacement_index < n:
                    reservoir[replacement_index] = row
            seen += 1

    if columns is None:
        # Empty CSV/JSONL sources still have a useful column schema where the
        # reader can infer one; callers supply an empty frame when needed.
        columns = pd.Index([])
    sampled = pd.DataFrame.from_records(reservoir, columns=columns)
    return sampled, seen


def _sample_csv(path: Path, n: int, random_state: int | None) -> tuple[pd.DataFrame, int]:
    reader = _read_csv(path, chunksize=_CHUNK_SIZE)
    sampled, row_count = _reservoir_from_chunks(reader, n, random_state)
    if len(sampled.columns) == 0:
        # pandas yields no chunks for a header-only CSV; inspect only the header.
        empty_frame = _read_csv(path, nrows=0)
        sampled = pd.DataFrame(columns=empty_frame.columns)
    return sampled, row_count


def _first_non_whitespace_character(path: Path) -> str:
    with path.open("r", encoding="utf-8-sig") as file_handle:
        while character := file_handle.read(1):
            if not character.isspace():
                return character
    return ""


def _read_csv(path: Path, **kwargs: Any) -> Any:
    """Read CSV text consistently with DuckDB's empty-field null handling."""
    return pd.read_csv(path, keep_default_na=False, na_values=[""], **kwargs)


def _sample_json(path: Path, n: int, random_state: int | None) -> tuple[pd.DataFrame, int]:
    # JSON arrays / objects are not line-oriented records and pandas has no
    # chunked parser for them. JSON Lines can be streamed with chunksize.
    if _first_non_whitespace_character(path) == "[":
        frame = pd.read_json(path)
        return _sample_frame(frame, n, random_state)

    try:
        reader: Iterator[pd.DataFrame] = pd.read_json(
            path,
            lines=True,
            chunksize=_CHUNK_SIZE,
        )
        return _reservoir_from_chunks(reader, n, random_state)
    except ValueError:
        # A regular JSON object may not be accepted by the JSON Lines parser.
        frame = pd.read_json(path)
        return _sample_frame(frame, n, random_state)


def _sample_frame(
    frame: pd.DataFrame,
    n: int,
    random_state: int | None,
) -> tuple[pd.DataFrame, int]:
    row_count = len(frame)
    sample_size = min(n, row_count)
    if sample_size == 0:
        return frame.iloc[:0].copy(), row_count
    if sample_size == row_count:
        return frame.copy(), row_count
    return frame.sample(n=sample_size, replace=False, random_state=random_state), row_count


def _sample_with_pandas(
    path: Path,
    n: int,
    random_state: int | None,
) -> tuple[pd.DataFrame, int]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _sample_csv(path, n, random_state)
    if suffix == ".json":
        return _sample_json(path, n, random_state)
    if suffix == ".parquet":
        # DataFrame.to_parquet/read_parquet requires an installed parquet engine
        # (normally pyarrow or fastparquet). pandas has no chunksize parameter.
        frame = pd.read_parquet(path)
        return _sample_frame(frame, n, random_state)
    raise AssertionError(f"unexpected validated suffix: {suffix}")


def sample_source(
    source: str | os.PathLike[str] | pd.DataFrame,
    n: int = 5000,
    random_state: int = 42,
) -> tuple[pd.DataFrame, int]:
    """Return a deterministic sample and the exact source row count.

    Args:
        source: A pandas DataFrame or a local ``.csv``, ``.parquet``, or
            ``.json`` file path. JSON Lines files are supported; nested JSON
            objects and arrays are represented as compact JSON text in samples.
        n: Maximum number of rows to return. Values larger than the source
            size return all rows. Zero returns an empty frame with its schema.
        random_state: Seed used for repeatable sampling. Pass ``None`` to opt
            out of deterministic sampling.

    Returns:
        A pair ``(sampled_frame, total_row_count)``. Sampling is without
        replacement, and the count always refers to the complete source.

    Raises:
        TypeError: If ``n`` or ``random_state`` has an unsupported type.
        ValueError: If ``n`` is negative or the file extension is unsupported.
        FileNotFoundError: If a supplied file path does not exist.
        ImportError: If a Parquet fallback is requested without a pandas
            Parquet engine installed.
    """
    n = _validate_n(n)
    random_state = _validate_random_state(random_state)

    if isinstance(source, pd.DataFrame):
        return _sample_frame(source, n, random_state)

    if not isinstance(source, str | os.PathLike):
        raise TypeError("source must be a pandas DataFrame or a file path")

    path = _resolve_source_path(source)
    duckdb = _get_duckdb()
    if duckdb is not None:
        sampled, row_count = _sample_with_duckdb(duckdb, path, n, random_state)
    else:
        sampled, row_count = _sample_with_pandas(path, n, random_state)
    if path.suffix.lower() == ".json":
        sampled = _normalize_nested_json_values(sampled)
    return sampled, row_count
