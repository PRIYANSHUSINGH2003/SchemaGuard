<div class="hero-panel">
  <p class="hero-kicker">Data reliability · Python · CI/CD</p>
  <h1>Trust the data contract.<br>Catch drift before production.</h1>
  <p>SchemaGuard profiles tabular data, surfaces quality and privacy signals, generates reviewable cleaning code, and turns observed data into versionable contracts for CI pipelines.</p>
  <div class="cta-row">
    <a class="md-button md-button--primary" href="getting-started/">Get started</a>
    <a class="md-button" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard">View source</a>
    <a class="md-button" href="https://pypi.org/project/schemaguard-engine/">PyPI package</a>
  </div>
</div>

<div class="feature-grid">
  <div class="feature-card"><h3>01 · Profile</h3><p>Inspect schemas, null rates, cardinality, numeric outliers, messy currency columns, and heuristic PII signals.</p></div>
  <div class="feature-card"><h3>02 · Plan</h3><p>Convert detected issues into ordered, risk-tagged cleaning proposals with human-readable reasons.</p></div>
  <div class="feature-card"><h3>03 · Generate</h3><p>Create standalone Pandas or Polars cleaning scripts and validate their sample shape before saving.</p></div>
  <div class="feature-card"><h3>04 · Contract</h3><p>Save observed schema expectations as JSON and use them as a batch-level CI gate.</p></div>
  <div class="feature-card"><h3>05 · Detect drift</h3><p>Compare schema, null rates, and population distributions using Population Stability Index.</p></div>
  <div class="feature-card"><h3>06 · Automate</h3><p>Run the same checks locally, from Python, or in an automated pipeline with a non-zero exit code.</p></div>
</div>

## Install

```bash
python -m pip install "schemaguard-engine[fast,cli]"
```

> The PyPI distribution is named `schemaguard-engine` to avoid colliding with an existing distribution named `schemaguard`. The import package is `schemaguard_engine`.

## The pipeline

```text
 CSV / Parquet / JSON / DataFrame
                │
                ▼
      Deterministic sampling
                │
                ▼
       Schema & risk profile
          │             │
          ▼             ▼
     Cleaning plan   JSON contract
          │             │
          ▼             ▼
   Pandas / Polars   Contract CI gate
    code generator       │
          │             ▼
          ▼        Pass / fail report
     Clean output         
                          
    Reference population ──► Schema + PSI drift report
```

## A quick Python example

```python
from schemaguard_engine import analyze, check, clean

report = analyze("incoming.csv", target="churn")
print(report.to_json())

# Generate a script to review and commit to source control.
cleaning = clean("incoming.csv", target="churn", engine="pandas")
cleaning.save("clean_incoming.py")

# Turn the profile into a versioned contract.
contract = report.contract()
contract.save("contracts/events-v1.json")
result = check("next_batch.csv", contract)
if not result.ok:
    raise SystemExit("Data contract failed: " + "; ".join(result.failures))
```

## Documentation map

- [Installation and first run](getting-started/)
- [Profiling and interpreting signals](guides/profiling/)
- [Cleaning plans and generated code](guides/cleaning/)
- [Data contracts and CI checks](guides/contracts/)
- [Schema and distribution drift](guides/drift/)
- [Python API reference](api/)
- [Release and PyPI publishing](maintainers/releasing/)

## Project status

SchemaGuard is an early-stage project (`0.1.x`). Its PII and leakage detectors are heuristic screens, inferred contracts require human review, and cleaning recommendations must be reviewed before production use. See [known limitations](limitations/).
