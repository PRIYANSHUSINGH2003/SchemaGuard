from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from schemaguard_engine.codegen import (
    _assert_value_parity,
    _execute_generated_transform,
    _python_literal,
    clean,
)
from schemaguard_engine.profiler import analyze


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


class _UntrustedDisplayObject:
    def __init__(self, marker: str) -> None:
        self.marker = marker

    def __str__(self) -> str:
        return "safe-category"

    def __repr__(self) -> str:
        return (
            "__import__('pathlib').Path("
            + repr(self.marker)
            + ").write_text('executed') or 'safe-category'"
        )


def test_python_literal_rejects_untrusted_repr_without_evaluating_it(tmp_path) -> None:
    marker = tmp_path / "repr-executed.txt"
    value = _UntrustedDisplayObject(str(marker))

    with pytest.raises(TypeError, match="unsupported type _UntrustedDisplayObject"):
        _python_literal(value)

    assert not marker.exists()


def test_clean_rejects_object_fill_values_before_generated_code_execution(tmp_path) -> None:
    marker = tmp_path / "generated-code-executed.txt"
    value = _UntrustedDisplayObject(str(marker))
    frame = pd.DataFrame({"category": [value, value, value, None, "safe-category"]})

    with pytest.raises(TypeError, match="Unsupported object value.*_UntrustedDisplayObject"):
        clean(frame, engine="pandas", validate=True)

    assert not marker.exists()


def test_value_parity_rejects_same_shape_with_different_values() -> None:
    expected = pd.DataFrame({"amount": [1, 2, 3]})
    actual = pd.DataFrame({"amount": [1, 99, 3]})

    with pytest.raises(RuntimeError, match="value-level parity"):
        _assert_value_parity(actual, expected)


def test_clean_does_not_embed_detected_pii_values_as_imputation_literals() -> None:
    frame = pd.DataFrame(
        {"email": ["alex@example.com", "sam@example.com", "lee@example.com", None]}
    )

    generated = clean(frame, engine="pandas", validate=True)

    assert "alex@example.com" not in generated.code
    assert "sam@example.com" not in generated.code
    assert all(
        step.operation != "fill_nulls" or "email" not in step.columns
        for step in generated.plan
    )


def test_numeric_pii_columns_are_not_cast_or_embedded() -> None:
    from schemaguard_engine.contract import DataContract

    frame = pd.DataFrame(
        {"card_number": ["4532015112830366", "4532015112830366", None]}
    )

    profile = analyze(frame)
    generated = clean(frame, engine="pandas", validate=False)
    contract = DataContract.from_report(profile)

    assert "payment-card number (Luhn-valid)" in profile.columns["card_number"]["pii"]
    assert all(
        "card_number" not in step.columns
        for step in generated.plan
        if step.operation != "drop_duplicates"
    )
    assert "pd.to_numeric" not in generated.code
    assert "4532015112830366" not in generated.code
    assert "numeric_bounds" not in contract.columns["card_number"]
    assert "4532015112830366" not in str(contract.to_dict())


def test_polars_datetime_fill_literal_uses_standard_library_datetime() -> None:
    frame = pd.DataFrame(
        {"created_at": pd.to_datetime(["2025-01-01", None, "2025-01-03"])}
    )

    generated = clean(frame, engine="polars", validate=False)

    assert "from datetime import date, datetime" in generated.code
    assert "datetime.fromisoformat('2025-01-01T00:00:00')" in generated.code
    assert "pd.Timestamp" not in generated.code
    compile(generated.code, "<generated-polars-script>", "exec")


def test_generated_validation_process_enforces_timeout() -> None:
    code = "def transform(df):\n    while True:\n        pass\n"
    with pytest.raises(RuntimeError, match="exceeded 1 seconds"):
        _execute_generated_transform(
            code,
            pd.DataFrame({"value": [1]}),
            "pandas",
            timeout_seconds=1,
        )


def test_generated_pandas_script_supports_python_date_fill_literals() -> None:
    frame = pd.DataFrame(
        {"created_at": [date(2026, 1, 1), None, date(2026, 1, 3)]}
    )

    generated = clean(frame, engine="pandas", validate=True)

    assert generated.validation["passed"] is True
    assert "date.fromisoformat" in generated.code

def test_generated_polars_script_reads_regular_json_arrays(tmp_path) -> None:
    pytest.importorskip("polars")
    generated = clean(pd.DataFrame({"value": [1, 2]}), engine="polars", validate=False)
    source = tmp_path / "values.json"
    source.write_text('[{"value": 1}, {"value": 2}]', encoding="utf-8")
    namespace = {"__name__": "generated_test"}
    exec(generated.code, namespace)

    output = namespace["scan_source"](source).collect().to_dict(as_series=False)

    assert output == {"value": [1, 2]}

def test_default_generated_output_works_without_a_parquet_engine(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "input.csv"
    pd.DataFrame({"value": [1, 2, 3]}).to_csv(source, index=False)
    generated = clean(pd.DataFrame({"value": [1, 2, 3]}), validate=False)
    namespace = {"__name__": "generated_test"}
    exec(generated.code, namespace)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["generated_cleaner.py", str(source)])

    namespace["main"]()

    output = pd.read_csv(tmp_path / "cleaned.csv")
    assert output["value"].tolist() == [1, 2, 3]
    assert "DEFAULT_OUTPUT = 'cleaned.csv'" in generated.code

def test_generated_scripts_keep_only_the_input_basename(tmp_path) -> None:
    private_dir = tmp_path / "local-user-directory"
    private_dir.mkdir()
    source = private_dir / "orders.csv"
    pd.DataFrame({"value": [1, 2, 3]}).to_csv(source, index=False)

    generated = clean(source, validate=False)

    assert "DEFAULT_INPUT = 'orders.csv'" in generated.code
    assert str(private_dir) not in generated.code
