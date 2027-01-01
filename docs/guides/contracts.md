# Data contracts

A `DataContract` is a versionable snapshot of the schema and statistical expectations observed in a reference dataset. Save it beside your pipeline code, review it with the data owner, and use it to check every incoming batch before downstream jobs run.

<div class="sg-pill"><span class="sg-pill__dot"></span> JSON contract · Python API · CI exit code</div>

## The contract workflow

<h2 class="sg-step-heading"><span class="sg-step-badge">01</span> Create a contract from a trusted reference</h2>

Start with a representative batch whose shape and values are understood. `analyze()` profiles a deterministic sample; `report.contract()` turns its observed expectations into a `DataContract`.

```python
from schemaguard_engine import analyze

report = analyze(
    "datasets/trusted_orders.parquet",
    n=5_000,
    random_state=42,
)

contract = report.contract()
contract.save("contracts/orders-v1.json")
```

The generated contract is a starting point, not an automatically approved business policy. Review expected columns, semantic types, null tolerances, numeric bounds, and categorical values before enforcing it.

<h2 class="sg-step-heading"><span class="sg-step-badge">02</span> Understand the JSON contract</h2>

A version 1 contract stores source metadata at the top level and one specification per column. The example below shows the shape of a contract; values are illustrative and should be generated from, or checked against, your own reference data.

<div class="sg-contract-anatomy">
  <div class="sg-contract-anatomy__head"><strong>contracts/orders-v1.json</strong><span>JSON · schema contract v1</span></div>
  <pre><code>{
  "version": 1,
  "source_rows": 125000,
  "metadata": {
    "generated_from_sample_rows": 5000
  },
  "columns": {
    "customer_id": {
      "type": "id",
      "dtype_family": "string",
      "numeric_text": false,
      "max_null_percentage": 0.0,
      "sample_null_percentage": 0.0
    },
    "order_total": {
      "type": "float",
      "dtype_family": "numeric",
      "numeric_text": false,
      "max_null_percentage": 1.5,
      "sample_null_percentage": 0.4,
      "numeric_bounds": [1.0, 8500.0],
      "numeric_lower_tail_percentage": 0.0,
      "numeric_upper_tail_percentage": 0.0,
      "non_negative": true
    },
    "region": {
      "type": "categorical",
      "dtype_family": "string",
      "numeric_text": false,
      "max_null_percentage": 2.0,
      "sample_null_percentage": 0.8,
      "allowed_values": ["north", "south", "west"]
    }
  }
}</code></pre>
</div>

### What the fields mean

| Field | Meaning |
|---|---|
| `version` | Contract format version. The current implementation writes version `1`. |
| `source_rows` | Row count of the reference source reported during profiling. |
| `metadata.generated_from_sample_rows` | Number of rows used to infer the contract statistics. |
| `columns` | Mapping of column names to their expected type and constraints. |
| `type` | Inferred semantic type, such as `integer`, `float`, `id`, or `categorical`. |
| `dtype_family` | Broad storage family such as `numeric`, `string`, `boolean`, or `datetime`. |
| `max_null_percentage` | Highest permitted missing-value percentage for the column. |
| `sample_null_percentage` | Missing-value percentage observed in the reference sample. |
| `numeric_bounds` | Reference lower and upper numeric quantiles when available. |
| `numeric_lower_tail_percentage` / `numeric_upper_tail_percentage` | Reference tail rates used when checking the numeric bounds. |
| `non_negative` | Whether negative numeric values are rejected. |
| `allowed_values` | Observed categorical values when the sample contains no more than 500 distinct non-null values. |

`numeric_text` marks values that look numeric but are stored as text. The contract also stores `source_rows` and sample metadata, but those counts do not mean every column statistic was calculated over every source row.

<h2 class="sg-step-heading"><span class="sg-step-badge">03</span> Validate a new batch</h2>

Load the saved JSON rather than rebuilding expectations from the incoming dataset. The `check()` function accepts a Pandas DataFrame or a supported local CSV, Parquet, or JSON path.

```python
from schemaguard_engine import check
from schemaguard_engine.contract import DataContract

expected = DataContract.load("contracts/orders-v1.json")
result = check("datasets/incoming_orders.csv", expected)

print(result.ok)
print(result.rows_checked)
for failure in result.failures:
    print(failure)

if not result.ok:
    raise SystemExit("Data contract failed")
```

`CheckResult` contains `ok`, `failures`, and `rows_checked`. It is a batch-level result: the current API does not return a row-level quarantine mask.

For CSV inputs, blank fields are treated as null consistently whether the optional DuckDB reader is installed or the Pandas fallback is used. Text values such as `NA` and `None` remain literal strings, not missing-value markers.

<h2 class="sg-step-heading"><span class="sg-step-badge">04</span> Enforce the contract in GitHub Actions</h2>

Commit the reviewed contract to the repository. Run the same CLI gate in a workflow so a violating batch fails the job with a non-zero exit status.

```yaml
name: data-contract

on:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  validate-orders:
    runs-on: ubuntu-latest
    steps:
      - name: Check out repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install SchemaGuard
        run: python -m pip install "schemaguard-engine[fast,cli]"

      - name: Validate incoming data
        run: sguard check datasets/orders.csv --contract contracts/orders-v1.json
```

The example assumes the dataset is available in the checked-out workspace. For data stored outside the repository, add an authenticated retrieval step and avoid printing credentials or sensitive rows in workflow logs. The `fast` extra installs DuckDB for file-based validation acceleration; the core install retains its Pandas path.

### What a failed check looks like

<div class="sg-output" role="region" aria-label="Illustrative SchemaGuard contract failure output">
  <div class="sg-output__head"><span>sguard / contract gate</span><span>ILLUSTRATIVE OUTPUT</span></div>
  <pre><code><span class="sg-output__meta">Rows checked: 12,480</span>
<span class="sg-output__fail">FAIL</span> Column 'region' has 14 values outside the allowed category set.
<span class="sg-output__fail">FAIL</span> Column 'order_total' null rate 3.20% exceeds 1.50%.
<span class="sg-output__meta">Process finished with exit code 1</span></code></pre>
</div>

GitHub Actions marks the step as failed when the command exits non-zero. Review the contract and source batch to determine whether the data changed unexpectedly or the contract needs an intentional update.

## Export a standalone check script

For environments that do not install the SchemaGuard CLI, export a self-contained Python checker:

```python
from schemaguard_engine.contract import DataContract

contract = DataContract.load("contracts/orders-v1.json")
contract.export_ci_script("scripts/check_orders_contract.py")
```

The generated script uses Pandas to read and validate supported inputs. Parquet files also need a Pandas Parquet engine installed. Review the generated script and pin its runtime dependencies in the environment where it will run.

## Review and version contracts

Before committing a new contract, check that:

- The reference batch represents the intended production population.
- Required columns and inferred semantic types match business expectations.
- Null tolerances reflect acceptable business behavior rather than a convenient sample statistic.
- Numeric bounds and categorical allow-lists are expected, not accidental artifacts of the sample window.
- The contract does not expose sensitive values or internal identifiers that should not be committed.
- A deliberate schema change is reviewed as a code change, with a reason and an owner.

Prefer a new versioned filename for intentional breaking changes, such as `orders-v2.json`, rather than silently replacing a contract used by production jobs.

!!! warning "Sample-derived contracts need human approval"

    SchemaGuard derives much of a contract from a deterministic sample. Rare categories and tail values can be missed, and inferred limits are not automatically business rules. Review the contract before enabling it as a production gate. See [limitations and safe use](../limitations/).

## Related guides

- [Profile a dataset](profiling.md) to understand the signals used during inference.
- [Generate cleaning code](cleaning.md) to create reviewable transformations.
- [Detect schema and population drift](drift.md) to compare a new batch against a reference.
- [Contributing](../contributing.md) for development and regression-test guidance.
