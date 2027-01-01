from __future__ import annotations

import subprocess
import sys

import pandas as pd
import pytest

from schemaguard_engine.contract import DataContract, _duckdb_type_kind, _duckdb_type_matches, check
from schemaguard_engine.drift import _psi_categorical, compare
from schemaguard_engine.profiler import analyze


def reference_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "amount": [10, 12, 14, 16, 18, 20, 22, 24, 26, 28],
            "region": ["north", "south"] * 5,
            "active": [True, False] * 5,
        }
    )


def test_contract_roundtrip_and_passes_reference_data(tmp_path) -> None:
    contract = analyze(reference_frame()).contract()
    path = contract.save(tmp_path / "schema.json")
    loaded = DataContract.load(path)

    result = check(reference_frame(), loaded)

    assert loaded.columns.keys() == contract.columns.keys()
    assert result.ok is True
    assert result.rows_checked == 10


def test_contract_fails_on_new_category_and_out_of_bounds_values() -> None:
    contract = analyze(reference_frame()).contract()
    incoming = reference_frame().copy()
    incoming.loc[0, "region"] = "moon"
    incoming.loc[1, "amount"] = 1_000

    result = check(incoming, contract)

    assert result.ok is False
    assert any("allowed category" in failure for failure in result.failures)
    assert any("upper bound" in failure for failure in result.failures)


def test_exported_ci_script_exits_one_for_contract_violation(tmp_path) -> None:
    contract = analyze(reference_frame()).contract()
    script = contract.export_ci_script(tmp_path / "check_contract.py")
    bad_data = reference_frame()
    bad_data.loc[0, "region"] = "unknown-region"
    csv_path = tmp_path / "incoming.csv"
    bad_data.to_csv(csv_path, index=False)

    result = subprocess.run(
        [sys.executable, str(script), str(csv_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "FAIL:" in result.stdout


def test_detects_large_distribution_drift_and_schema_changes() -> None:
    reference = pd.DataFrame(
        {
            "amount": [float(value) for value in range(100)],
            "segment": ["A", "B"] * 50,
        }
    )
    current = pd.DataFrame(
        {
            "amount": [float(value + 1_000) for value in range(100)],
            "segment": ["A"] * 95 + ["B"] * 5,
            "new_field": [1] * 100,
        }
    )

    report = compare(reference, current)

    assert report.added_columns == ["new_field"]
    assert report.psi["amount"] >= 0.25
    assert report.psi_status["amount"] == "major"
    assert report.psi_status["segment"] in {"moderate", "major"}
    assert report.has_drift is True


def test_detects_type_change_and_null_rate_spike() -> None:
    reference = pd.DataFrame({"amount": [1, 2, 3, 4, 5], "region": ["A", "B", "A", "B", "A"]})
    current = pd.DataFrame({"amount": ["unknown", None, None, None, None], "region": ["A", "B", None, None, None]})

    report = compare(reference, current)

    assert "amount" in report.type_changes
    assert report.null_rate_changes["region"]["delta_percentage_points"] >= 5.0
    assert any("Null-rate spike" in warning for warning in report.warnings)


def test_contract_checks_csv_file_path(tmp_path) -> None:
    contract = analyze(reference_frame()).contract()
    valid_path = tmp_path / "valid.csv"
    reference_frame().to_csv(valid_path, index=False)

    valid_result = check(valid_path, contract)

    assert valid_result.ok is True
    assert valid_result.rows_checked == 10

    invalid = reference_frame()
    invalid.loc[0, "region"] = "unseen"
    invalid.loc[1, "amount"] = 10_000
    invalid_path = tmp_path / "invalid.csv"
    invalid.to_csv(invalid_path, index=False)
    invalid_result = check(invalid_path, contract)

    assert invalid_result.ok is False
    assert any("allowed category" in failure for failure in invalid_result.failures)


@pytest.mark.parametrize(
    ("series", "dtype_family", "expected"),
    [
        (pd.Series([101, 102, 103]), "numeric", True),
        (pd.Series(["101", "102", "103"]), "numeric", False),
        (pd.Series(["A", "B", "C"]), "string", True),
        (pd.Series([1, 2, 3]), "string", False),
    ],
)
def test_identifier_type_family_is_enforced(series, dtype_family, expected) -> None:
    contract = DataContract(
        columns={"customer_id": {"type": "id", "dtype_family": dtype_family}}
    )

    result = check(pd.DataFrame({"customer_id": series}), contract)

    assert result.ok is expected


def test_string_datetime_contract_accepts_parseable_values_and_rejects_invalid() -> None:
    contract = DataContract(
        columns={"created_at": {"type": "datetime", "dtype_family": "string"}}
    )

    valid = check(
        pd.DataFrame({"created_at": ["2026-01-01", "2026-01-02", None]}),
        contract,
    )
    invalid = check(
        pd.DataFrame({"created_at": ["yesterday", "not-a-date", None]}),
        contract,
    )

    assert valid.ok is True
    assert invalid.ok is False


def test_numeric_text_contract_requires_ninety_five_percent_parseability() -> None:
    contract = DataContract(
        columns={"amount": {"type": "float", "dtype_family": "string", "numeric_text": True}}
    )
    incoming = pd.DataFrame({"amount": ["₹100", "$200", "not-a-number", "300"]})

    result = check(incoming, contract)

    assert result.ok is False
    assert any("type" in failure for failure in result.failures)


def test_exported_ci_script_enforces_identifier_dtype_family(tmp_path) -> None:
    contract = DataContract(
        columns={"customer_id": {"type": "id", "dtype_family": "string"}}
    )
    script = contract.export_ci_script(tmp_path / "check_contract.py")
    source = tmp_path / "incoming.csv"
    pd.DataFrame({"customer_id": [100, 101]}).to_csv(source, index=False)

    result = subprocess.run(
        [sys.executable, str(script), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "type does not match" in result.stdout


def test_duckdb_and_pandas_contract_results_match_when_duckdb_is_available(
    tmp_path, monkeypatch
) -> None:
    pytest.importorskip("duckdb")
    import sys

    contract = DataContract(
        columns={"customer_id": {"type": "id", "dtype_family": "string"}}
    )
    source = tmp_path / "incoming.csv"
    pd.DataFrame({"customer_id": [100, 101]}).to_csv(source, index=False)

    duckdb_result = check(source, contract)
    monkeypatch.setitem(sys.modules, "duckdb", None)
    pandas_result = check(source, contract)

    assert duckdb_result.ok == pandas_result.ok is False
    assert duckdb_result.rows_checked == pandas_result.rows_checked == 2


def test_psi_null_bucket_does_not_collide_with_literal_category() -> None:
    token = "<SCHEMAGUARD_NULL>"
    reference = pd.Series([token] * 100 + [None] * 100)
    current = pd.Series([token] * 200)

    value = _psi_categorical(reference, current)

    assert value >= 0.25


@pytest.mark.parametrize(
    ("actual_type", "spec", "expected"),
    [
        ("BIGINT", {"type": "id", "dtype_family": "numeric"}, True),
        ("VARCHAR", {"type": "id", "dtype_family": "numeric"}, False),
        ("VARCHAR", {"type": "id", "dtype_family": "string"}, True),
        ("BIGINT", {"type": "id", "dtype_family": "string"}, False),
        ("DOUBLE", {"type": "integer", "dtype_family": "numeric"}, True),
        ("VARCHAR", {"type": "datetime", "dtype_family": "string"}, True),
        ("DATE", {"type": "datetime", "dtype_family": "datetime"}, True),
        ("POINT_2D", {"type": "integer", "dtype_family": "numeric"}, False),
        ("POINT_2D", {"type": "id", "dtype_family": "numeric"}, False),
        ("DECIMAL(18, 2)", {"type": "integer", "dtype_family": "numeric"}, True),
        ("UINTEGER", {"type": "id", "dtype_family": "numeric"}, True),
        ("INTERVAL", {"type": "float", "dtype_family": "numeric"}, False),
    ],
)
def test_duckdb_type_family_rules(actual_type, spec, expected) -> None:
    assert _duckdb_type_matches(actual_type, spec) is expected


@pytest.mark.parametrize(
    ("actual_type", "expected_kind"),
    [
        ("POINT_2D", "other"),
        ("INTERVAL", "other"),
        ("FLOAT8", "numeric"),
        ("INTEGER", "integer"),
        ("UINTEGER", "integer"),
        ("DECIMAL(18, 2)", "numeric"),
        ("VARCHAR", "string"),
        ("TIMESTAMP WITH TIME ZONE", "datetime"),
    ],
)
def test_duckdb_type_classifier_matches_type_names_not_substrings(actual_type, expected_kind) -> None:
    assert _duckdb_type_kind(actual_type) == expected_kind


def test_contract_does_not_persist_detected_pii_as_allowed_values() -> None:
    frame = pd.DataFrame(
        {"email": ["alex@example.com", "sam@example.com", "lee@example.com", None]}
    )

    report = analyze(frame)
    contract = report.contract()

    assert report.columns["email"].get("pii") == ["email address"]
    assert "allowed_values" not in contract.columns["email"]


def test_contract_loader_rejects_invalid_schema_fields(tmp_path) -> None:
    path = tmp_path / "bad-contract.json"
    path.write_text(
        '{"version": 1, "source_rows": 3, "columns": {'
        '"amount": {"type": "integer", "max_null_percentage": 120}'
        '}}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="between 0 and 100"):
        DataContract.load(path)


def test_contract_loader_rejects_non_object_json_root(tmp_path) -> None:
    path = tmp_path / "not-a-contract.json"
    path.write_text('[1, 2, 3]', encoding="utf-8")

    with pytest.raises(ValueError, match="JSON object"):
        DataContract.load(path)


def test_integer_contract_rejects_fractional_float_values() -> None:
    contract = DataContract(
        columns={"count": {"type": "integer", "dtype_family": "numeric"}}
    )

    result = check(pd.DataFrame({"count": [10.000001, 20.0]}), contract)

    assert result.ok is False
    assert any("expected integer" in failure for failure in result.failures)


def test_contract_rejects_unsupported_future_version() -> None:
    contract = DataContract(columns={}, version=2)

    with pytest.raises(ValueError, match="unsupported contract version"):
        contract.validate()


def test_contract_rejects_non_finite_metadata() -> None:
    contract = DataContract(columns={}, metadata={"threshold": float("nan")})

    with pytest.raises(ValueError, match="NaN or infinity"):
        contract.validate()


def test_contract_check_rejects_ambiguous_dataframe_columns() -> None:
    contract = DataContract(columns={"value": {"type": "integer"}})
    duplicate = pd.DataFrame([[1, 2]], columns=["value", "value"])
    with pytest.raises(ValueError, match="column names must be unique"):
        check(duplicate, contract)

    non_string = pd.DataFrame([[1]], columns=[1])
    with pytest.raises(TypeError, match="column names must be strings"):
        check(non_string, DataContract(columns={"1": {"type": "integer"}}))


def test_numeric_text_integer_contract_rejects_fractional_numeric_strings() -> None:
    contract = DataContract(
        columns={"quantity": {"type": "integer", "dtype_family": "string", "numeric_text": True}}
    )

    valid = check(pd.DataFrame({"quantity": ["1", "2", "3"]}), contract)
    invalid = check(pd.DataFrame({"quantity": ["1.5", "2", "3"]}), contract)

    assert valid.ok is True
    assert invalid.ok is False
    assert any("expected integer" in failure for failure in invalid.failures)


def test_exported_script_rejects_fractional_numeric_text_for_integer_contract(tmp_path) -> None:
    contract = DataContract(
        columns={"quantity": {"type": "integer", "dtype_family": "string", "numeric_text": True}}
    )
    script = contract.export_ci_script(tmp_path / "check_contract.py")
    source = tmp_path / "incoming.csv"
    pd.DataFrame({"quantity": ["1.5", "2", "3"]}).to_csv(source, index=False)

    result = subprocess.run(
        [sys.executable, str(script), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "type does not match" in result.stdout


@pytest.mark.parametrize("values", [["1.5", "2", "3"], ["1", "2", "3"]])
def test_duckdb_numeric_text_integer_contract_when_available(tmp_path, values) -> None:
    pytest.importorskip("duckdb")
    contract = DataContract(
        columns={"quantity": {"type": "integer", "dtype_family": "string", "numeric_text": True}}
    )
    source = tmp_path / "incoming.csv"
    pd.DataFrame({"quantity": values}).to_csv(source, index=False)

    result = check(source, contract)

    assert result.ok is (values == ["1", "2", "3"])


def test_contract_check_reports_complex_numeric_mismatch_without_crashing() -> None:
    contract = DataContract(
        columns={"measurement": {"type": "float", "dtype_family": "numeric", "numeric_bounds": [0, 10]}}
    )

    result = check(pd.DataFrame({"measurement": [1 + 2j, 2 + 3j]}), contract)

    assert result.ok is False
    assert any("complex" in failure.lower() or "type" in failure.lower() for failure in result.failures)


def test_contract_loader_rejects_duplicate_json_keys(tmp_path) -> None:
    path = tmp_path / "duplicate.json"
    path.write_text(
        '{"version": 1, "version": 1, "columns": {}}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate JSON key"):
        DataContract.load(path)


def test_numeric_bounds_use_non_null_numeric_values_as_the_denominator(tmp_path) -> None:
    reference = pd.DataFrame({"amount": list(range(100)) + [None] * 100})
    contract = analyze(reference, n=len(reference)).contract()
    baseline = check(reference, contract)
    assert baseline.ok is True

    incoming = reference.copy()
    incoming.loc[100, "amount"] = -100
    dataframe_result = check(incoming, contract)
    assert dataframe_result.ok is False
    assert any("lower bound" in failure for failure in dataframe_result.failures)

    source = tmp_path / "incoming.csv"
    incoming.to_csv(source, index=False)
    file_result = check(source, contract)
    assert file_result.ok is False
    assert any("lower bound" in failure for failure in file_result.failures)

    script = contract.export_ci_script(tmp_path / "check_contract.py")
    script_result = subprocess.run(
        [sys.executable, str(script), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert script_result.returncode == 1
    assert "lower bound" in script_result.stdout

def test_datetime_contract_from_csv_accepts_equivalent_dataframe_strings(tmp_path) -> None:
    source = tmp_path / "dates.csv"
    source.write_text(
        "created_at\n2026-01-01 10:11:12\n2026-01-02 10:11:12\n",
        encoding="utf-8",
    )
    contract = analyze(source).contract()
    equivalent_frame = pd.read_csv(source)

    result = check(equivalent_frame, contract)

    assert result.ok is True
    assert result.rows_checked == 2
    script = contract.export_ci_script(tmp_path / "check_dates.py")
    script_result = subprocess.run(
        [sys.executable, str(script), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert script_result.returncode == 0

def test_csv_text_sentinels_have_consistent_null_semantics(tmp_path, monkeypatch) -> None:
    import sys

    source = tmp_path / "sentinels.csv"
    source.write_text('label\nNA\nNone\n""\n', encoding="utf-8")
    contract = DataContract(
        columns={
            "label": {
                "type": "categorical",
                "dtype_family": "string",
                "max_null_percentage": 34.0,
            }
        }
    )

    with_duckdb = check(source, contract)
    monkeypatch.setitem(sys.modules, "duckdb", None)
    without_duckdb = check(source, contract)

    assert with_duckdb.ok is True
    assert without_duckdb.ok is True
    assert with_duckdb.rows_checked == without_duckdb.rows_checked == 3
    script = contract.export_ci_script(tmp_path / "check_sentinels.py")
    script_result = subprocess.run(
        [sys.executable, str(script), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert script_result.returncode == 0

def test_contract_rejects_identifier_dtype_family_change() -> None:
    contract = DataContract(
        columns={
            "customer_id": {
                "type": "id",
                "dtype_family": "numeric",
                "max_null_percentage": 0.0,
            }
        }
    )

    result = check(pd.DataFrame({"customer_id": ["C-100", "C-101"]}), contract)

    assert result.ok is False
    assert any("type" in failure.lower() for failure in result.failures)

def test_contract_accepts_string_identifier_and_rejects_numeric_for_string_id() -> None:
    string_contract = DataContract(
        columns={
            "customer_id": {
                "type": "id",
                "dtype_family": "string",
                "max_null_percentage": 0.0,
            }
        }
    )
    valid = check(pd.DataFrame({"customer_id": ["C-100", "C-101"]}), string_contract)
    invalid = check(pd.DataFrame({"customer_id": [100, 101]}), string_contract)

    assert valid.ok is True
    assert invalid.ok is False

def test_identifier_values_do_not_report_population_psi() -> None:
    reference = pd.DataFrame({"customer_id": [f"customer-{index}" for index in range(100)]})
    current = pd.DataFrame({"customer_id": [f"customer-{index + 1000}" for index in range(100)]})

    report = compare(reference, current)

    assert "customer_id" not in report.psi
    assert any("Skipped population PSI" in warning for warning in report.warnings)

def test_entirely_null_numeric_column_keeps_null_rate_and_nonzero_psi() -> None:
    reference = pd.DataFrame({"amount": list(range(100))})
    current = pd.DataFrame({"amount": pd.Series([float("nan")] * 100, dtype="float64")})

    report = compare(reference, current)

    assert report.null_rate_changes["amount"]["delta_percentage_points"] == 100.0
    assert any("Null-rate spike" in warning for warning in report.warnings)
    assert report.psi["amount"] > 0.0
