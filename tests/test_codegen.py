from __future__ import annotations

import pandas as pd
import pytest

from schemaguard_engine.codegen import clean


def sample_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "customer_id": [1, 2, 3, 4, 4],
            "price": ["₹1,000", "$2,500", "3,000", "4,000", "4,000"],
            "segment": [" retail ", "business", None, " retail ", " retail "],
            "notes": ["alpha", "beta", "gamma", "delta", "delta"],
        }
    )


def test_generated_pandas_script_compiles_and_passes_parity_validation(tmp_path) -> None:
    frame = sample_frame()

    generated = clean(frame, engine="pandas", validate=True)

    assert generated.validation["passed"] is True
    assert generated.engine == "pandas"
    assert generated.plan
    assert all(step.risk in {"low", "medium", "high"} for step in generated.plan)
    assert all(0.0 <= step.confidence <= 1.0 for step in generated.plan)
    assert "def transform(df):" in generated.code
    assert "import schemaguard_engine" not in generated.code
    script_path = generated.save(tmp_path / "clean_data.py")
    assert script_path.read_text(encoding="utf-8") == generated.code

    namespace = {"__name__": "generated_test"}
    exec(compile(generated.code, str(script_path), "exec"), namespace)
    output = namespace["transform"](frame)
    assert list(output.columns) == ["price", "segment", "notes"]
    assert len(output) == generated.validation["sample_rows_after"]


def test_generated_polars_script_is_lazy_and_passes_parity_validation() -> None:
    pytest.importorskip("polars")
    frame = sample_frame()

    generated = clean(frame, engine="polars", validate=True)

    assert generated.validation["passed"] is True
    assert "pl.scan_csv" in generated.code
    assert "sink_parquet" in generated.code
    assert "def transform(lf: pl.LazyFrame)" in generated.code
