from __future__ import annotations

import subprocess
import sys

import pandas as pd

from schemaguard_engine.contract import DataContract, check
from schemaguard_engine.drift import compare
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
    current = pd.DataFrame(
        {"amount": ["unknown", None, None, None, None], "region": ["A", "B", None, None, None]}
    )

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
