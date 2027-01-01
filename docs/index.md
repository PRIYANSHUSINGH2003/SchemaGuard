---
hide:
  - toc
---

<div class="sg-hero" role="region" aria-labelledby="sg-home-title">
  <div class="sg-hero__copy">
    <span class="sg-pill"><span class="sg-pill__dot" aria-hidden="true"></span> v0.1.0a2 Alpha <span aria-hidden="true">·</span> Python 3.10+ <span aria-hidden="true">·</span> MIT</span>
    <p class="sg-eyebrow">Data reliability engine for Python</p>
    <h1 id="sg-home-title">Make Data Quality <span class="sg-gradient-text">Observable, Testable, and Reliable.</span></h1>
    <p class="sg-hero__lede">Profile tabular datasets, generate reviewable cleaning code, validate portable JSON data contracts, and detect schema and population drift — from a Python-first workflow that fits the tools you already use.</p>
    <div class="sg-button-row" aria-label="Primary actions">
      <a class="sg-button sg-button--primary" href="getting-started/">Get Started <span aria-hidden="true">→</span></a>
      <a class="sg-button sg-button--secondary" href="getting-started/">Documentation</a>
      <a class="sg-button sg-button--text" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard" target="_blank" rel="noopener noreferrer">GitHub <span aria-hidden="true">↗</span></a>
    </div>
    <div class="sg-hero__meta" aria-label="Project characteristics">
      <span>Local-first execution</span>
      <span>Reviewable artifacts</span>
      <span>Python 3.10+</span>
    </div>
  </div>

  <div class="sg-hero__showcase" aria-label="Illustrative SchemaGuard profiling interface">
    <section class="sg-product-panel" aria-label="Illustrative data profile">
      <header class="sg-product-panel__header">
        <div>
          <span class="sg-product-panel__kicker">PROFILE REPORT</span>
          <strong>orders.csv</strong>
        </div>
        <span class="sg-product-panel__status"><i aria-hidden="true"></i> Example</span>
      </header>
      <div class="sg-product-panel__metrics" aria-label="Illustrative profile metadata">
        <div><span>ROWS</span><strong>125,000</strong></div>
        <div><span>COLUMNS</span><strong>18</strong></div>
        <div><span>NULLS</span><strong>2.4%</strong></div>
      </div>
      <div class="sg-product-panel__table">
        <div class="sg-product-panel__table-head"><span>Column</span><span>Type</span><span>Null</span><span>Status</span></div>
        <div class="sg-product-panel__row"><strong>order_id</strong><span>integer</span><span>0.0%</span><em>Complete</em></div>
        <div class="sg-product-panel__row"><strong>customer</strong><span>string</span><span>1.2%</span><em>Review</em></div>
        <div class="sg-product-panel__row"><strong>amount</strong><span>decimal</span><span>0.8%</span><em>Complete</em></div>
      </div>
      <div class="sg-product-panel__foot">
        <span>Illustrative profile values</span>
        <span>JSON contract</span>
      </div>
    </section>
  </div>
</div>

<div class="sg-trust-strip" aria-label="Verified ecosystem compatibility">
  <span class="sg-trust-strip__label">Built for</span>
  <span>Python 3.10+</span>
  <span>Pandas</span>
  <span>Optional DuckDB</span>
  <span>Optional Polars</span>
  <span>JSON Contracts</span>
  <span>CI Workflows</span>
</div>

<p class="sg-section-kicker">What the engine helps you do — Six core capabilities</p>
<h2>Everything you need to understand your data.</h2>
<p class="sg-section-intro">Move from inspection to repeatable checks with outputs your team can review, version, and run in its existing Python environment.</p>

<div class="sg-bento" aria-label="SchemaGuard capabilities">
  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3.5 5.5h17M6 12h12m-9.5 6.5h7"/><circle cx="8" cy="5.5" r="1.5"/><circle cx="15.5" cy="12" r="1.5"/><circle cx="10" cy="18.5" r="1.5"/></svg></span>
      <span class="sg-step-number">01 / PROFILE</span>
    </div>
    <h3>Dataset profiling</h3>
    <p>Inspect schema, missingness, cardinality, skew, outliers, duplicates, numeric text, and heuristic PII or leakage signals.</p>
    <a class="sg-card-link" href="guides/profiling/">Profiling guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 5.5h14M5 12h14M5 18.5h8"/><path d="m16 16.5 2 2 3.5-4"/></svg></span>
      <span class="sg-step-number">02 / CLEAN</span>
    </div>
    <h3>Reviewable cleaning plans</h3>
    <p>Turn detected issues into ordered proposals with risk, confidence, and a human-readable reason for each step.</p>
    <a class="sg-card-link" href="guides/cleaning/">Cleaning guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m8.5 7-5 5 5 5M15.5 7l5 5-5 5M13.5 4l-3 16"/></svg></span>
      <span class="sg-step-number">03 / GENERATE</span>
    </div>
    <h3>Pandas and Polars codegen</h3>
    <p>Generate standalone scripts with comments and optional sample-level parity validation for review before use.</p>
    <a class="sg-card-link" href="guides/cleaning/">Code generation</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3 20 6v5.5c0 4.8-2.8 7.8-8 9.5-5.2-1.7-8-4.7-8-9.5V6l8-3Z"/><path d="m8 12 2.5 2.5L16.5 9"/></svg></span>
      <span class="sg-step-number">04 / CONTRACT</span>
    </div>
    <h3>JSON data contracts</h3>
    <p>Capture observed expectations in a versionable contract and validate later batches with explicit failures.</p>
    <a class="sg-card-link" href="guides/contracts/">Contracts guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3.5 18.5h17M5 15l4-4 3 2 6-7"/><path d="M15 6h3v3"/></svg></span>
      <span class="sg-step-number">05 / DRIFT</span>
    </div>
    <h3>Schema and population drift</h3>
    <p>Compare batches for added or removed columns, type changes, null-rate movement, and PSI distribution shifts.</p>
    <a class="sg-card-link" href="guides/drift/">Drift guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 5h16v14H4zM8 9h8M8 13h5"/><path d="m15 17 2 2 4-4"/></svg></span>
      <span class="sg-step-number">06 / AUTOMATE</span>
    </div>
    <h3>CLI and CI workflow</h3>
    <p>Run analysis and contract checks from the terminal, Python code, or an existing continuous-integration job.</p>
    <a class="sg-card-link" href="getting-started/">Get started</a>
  </article>
</div>

<p class="sg-section-kicker">How the pieces fit together</p>
<h2>From input dataset to a repeatable quality gate</h2>
<p class="sg-section-intro">A deterministic sample informs profiling. The profile can support a cleaning proposal and a JSON contract, while a stable reference can be compared with a new batch.</p>

<div class="sg-pipeline" role="group" aria-label="SchemaGuard data reliability workflow">
  <div class="sg-pipeline__top">
    <article class="sg-pipeline-node sg-pipeline-node--source">
      <span class="sg-pipeline-node__step">01 / INPUT</span>
      <strong>Dataset</strong>
      <small>CSV · Parquet · JSON · DataFrame</small>
    </article>
    <svg class="sg-pipeline__arrow" viewBox="0 0 56 18" aria-hidden="true"><path d="M2 9h47m-7-6 7 6-7 6"/></svg>
    <article class="sg-pipeline-node sg-pipeline-node--sampler">
      <span class="sg-pipeline-node__step">02 / SAMPLE</span>
      <strong>Deterministic sampling</strong>
      <small>Repeatable sample and source context</small>
    </article>
    <svg class="sg-pipeline__arrow" viewBox="0 0 56 18" aria-hidden="true"><path d="M2 9h47m-7-6 7 6-7 6"/></svg>
    <article class="sg-pipeline-node sg-pipeline-node--profile">
      <span class="sg-pipeline-node__step">03 / PROFILE</span>
      <strong>Schema and quality signals</strong>
      <small>Types · nulls · outliers · heuristic signals</small>
    </article>
  </div>

  <div class="sg-pipeline__branch-wire" aria-hidden="true">
    <svg viewBox="0 0 1000 72" preserveAspectRatio="none"><path d="M900 1V22H300V62M900 22H700V62"/><path d="M300 54l-5 7h10zM700 54l-5 7h10z" class="sg-pipeline__arrowhead"/></svg>
  </div>

  <div class="sg-pipeline__branches">
    <article class="sg-pipeline-node sg-pipeline-node--clean">
      <span class="sg-pipeline-node__step">04A / CLEANING</span>
      <strong>Reviewable code generation</strong>
      <small>Pandas or Polars script artifact</small>
    </article>
    <article class="sg-pipeline-node sg-pipeline-node--contract">
      <span class="sg-pipeline-node__step">04B / CONTRACT</span>
      <strong>JSON contract validation</strong>
      <small>Enforce versioned rules with clear validation failures</small>
    </article>
  </div>

  <div class="sg-pipeline__merge-wire" aria-hidden="true">
    <svg viewBox="0 0 1000 62" preserveAspectRatio="none"><path d="M300 1V24H500V52M700 1V24H500"/><path d="M494 44l6 8 6-8"/></svg>
  </div>

  <div class="sg-pipeline__result">
    <article class="sg-pipeline-node sg-pipeline-node--drift">
      <span class="sg-pipeline-node__step">05 / COMPARE</span>
      <strong>Schema and population drift</strong>
      <small>Compare a new batch with a trusted baseline</small>
    </article>
  </div>
</div>
<p class="sg-pipeline-caption">DuckDB is an optional file-scan path. Pandas provides the core DataFrame workflow; Polars is an optional target for generated cleaning scripts.</p>

<p class="sg-section-kicker">A practical engineering approach</p>
<h2>Keep data quality close to the code</h2>
<p class="sg-section-intro">SchemaGuard focuses on inspectable outputs rather than opaque automation. The engine is designed to support engineering judgment, not replace it.</p>

<div class="sg-compare" aria-label="SchemaGuard engineering principles">
  <article class="sg-compare-card">
    <span class="sg-compare-card__label">01 / PYTHON FIRST</span>
    <h3>Fits an existing workflow</h3>
    <p>Work with familiar Python APIs, Pandas data, optional DuckDB scans, and terminal commands without requiring a hosted control plane.</p>
  </article>
  <article class="sg-compare-card">
    <span class="sg-compare-card__label">02 / REVIEWABLE</span>
    <h3>Make decisions inspectable</h3>
    <p>Cleaning steps include risk and rationale; inferred types and privacy signals remain heuristics that need context and human review.</p>
  </article>
  <article class="sg-compare-card sg-compare-card--featured">
    <span class="sg-compare-card__label">03 / PORTABLE</span>
    <h3>Version the expectations</h3>
    <p>Keep JSON contracts alongside code and run the same checks locally or from the CI system your team already operates.</p>
  </article>
</div>

<p class="sg-section-kicker">Start with a real Python workflow</p>
<h2 id="quickstart">Start with a few lines of Python.</h2>
<p class="sg-section-intro">The following example uses the public API exported by the current package. It assumes the optional command-line and acceleration extras are not needed for this Python workflow.</p>

```bash
python -m pip install schemaguard-engine
```

```python
from schemaguard_engine import analyze, check, clean
from schemaguard_engine.contract import DataContract

# Profile a reference batch with repeatable sampling.
report = analyze("orders.csv", n=5_000, random_state=42)
print(report.overview)

# Generate a standalone cleaning script to review before running.
artifact = clean("orders.csv", engine="pandas", validate=True)
artifact.save("clean_orders.py")

# Save the observed contract for later validation.
contract = report.contract()
contract.save("contracts/orders-v1.json")

# Check a subsequent batch against the reviewed contract.
expected = DataContract.load("contracts/orders-v1.json")
result = check("incoming_orders.csv", expected)
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

<section class="sg-deep-dives" aria-label="SchemaGuard feature deep dives">
  <article class="sg-deep-dive">
    <div class="sg-deep-dive__copy">
      <span class="sg-deep-dive__label">01 / PROFILING</span>
      <h3>Understand the dataset before changing it.</h3>
      <p>Inspect schema, missingness, cardinality, distributions, duplicates, and heuristic quality signals from a repeatable sample.</p>
      <a class="sg-card-link" href="guides/profiling/">Explore profiling</a>
    </div>
    <div class="sg-profile-preview" aria-label="Illustrative column profile">
      <div class="sg-profile-preview__head"><strong>Column profile</strong><span>Illustrative</span></div>
      <div class="sg-profile-preview__row"><span>order_id</span><span>integer</span><strong>Complete</strong></div>
      <div class="sg-profile-preview__row"><span>customer</span><span>string</span><strong>Review</strong></div>
      <div class="sg-profile-preview__row"><span>amount</span><span>decimal</span><strong>Complete</strong></div>
    </div>
  </article>

  <article class="sg-deep-dive sg-deep-dive--reverse">
    <div class="sg-contract-preview" aria-label="Illustrative JSON contract preview">
      <div class="sg-contract-preview__head"><strong>orders-v1.json</strong><span>Valid structure</span></div>
      <pre><code>{
  "version": 1,
  "columns": {
    "order_id": {
      "type": "integer",
      "max_null_percentage": 0.0
    }
  }
}</code></pre>
    </div>
    <div class="sg-deep-dive__copy">
      <span class="sg-deep-dive__label">02 / CONTRACTS</span>
      <h3>Version expectations beside the code.</h3>
      <p>Keep portable JSON contracts in source control and run explicit validation against incoming batches in local or CI workflows.</p>
      <a class="sg-card-link" href="guides/contracts/">Explore contracts</a>
    </div>
  </article>

  <article class="sg-deep-dive">
    <div class="sg-deep-dive__copy">
      <span class="sg-deep-dive__label">03 / DRIFT</span>
      <h3>Compare baseline behavior with incoming data.</h3>
      <p>Review schema changes, null-rate movement, and population distribution shifts against an identified reference batch.</p>
      <a class="sg-card-link" href="guides/drift/">Explore drift</a>
    </div>
    <div class="sg-drift-preview" aria-label="Illustrative drift comparison">
      <div class="sg-drift-preview__head"><strong>Reference vs incoming</strong><span>Illustrative</span></div>
      <div class="sg-drift-preview__row"><span>Added column</span><em>None</em></div>
      <div class="sg-drift-preview__row"><span>Type changes</span><em>0</em></div>
      <div class="sg-drift-preview__row"><span>Population shift</span><em>Review</em></div>
    </div>
  </article>
</section>

<p class="sg-section-kicker">Documentation directory</p>
<h2>Explore the documentation.</h2>

<div class="sg-doc-links" aria-label="Documentation shortcuts">
  <a class="sg-doc-link" href="getting-started/"><span class="sg-doc-link__eyebrow">01 / START</span><strong>Getting started</strong><span>Install the package and run your first profile.</span></a>
  <a class="sg-doc-link" href="guides/profiling/"><span class="sg-doc-link__eyebrow">02 / INSPECT</span><strong>Profiling</strong><span>Understand sample statistics and quality signals.</span></a>
  <a class="sg-doc-link" href="guides/cleaning/"><span class="sg-doc-link__eyebrow">03 / REMEDIATE</span><strong>Cleaning</strong><span>Review plans and generated Python scripts.</span></a>
  <a class="sg-doc-link" href="guides/contracts/"><span class="sg-doc-link__eyebrow">04 / ENFORCE</span><strong>Contracts</strong><span>Define and validate portable JSON expectations.</span></a>
  <a class="sg-doc-link" href="guides/drift/"><span class="sg-doc-link__eyebrow">05 / MONITOR</span><strong>Drift</strong><span>Compare schema and population behavior.</span></a>
  <a class="sg-doc-link" href="api/"><span class="sg-doc-link__eyebrow">06 / REFERENCE</span><strong>Python API</strong><span>See public functions and return objects.</span></a>
  <a class="sg-doc-link" href="limitations/"><span class="sg-doc-link__eyebrow">07 / CONTEXT</span><strong>Limitations</strong><span>Understand sampling and heuristic boundaries.</span></a>
  <a class="sg-doc-link" href="contributing/"><span class="sg-doc-link__eyebrow">08 / COMMUNITY</span><strong>Contributing</strong><span>Help improve tests, code, and documentation.</span></a>
</div>

!!! warning "Alpha software: review outputs before production use"

    SchemaGuard is an early-stage project (`0.1.x`). PII and target-leakage detection are heuristic screens; inferred contracts describe observed sample behavior rather than business policy; and generated cleaning operations can change or remove data. Review the output and read the [known limitations](limitations/) before using results to gate production pipelines.

<section class="sg-final-cta" aria-labelledby="sg-final-title">
  <div>
    <p class="sg-eyebrow">Python-first data reliability</p>
    <h2 id="sg-final-title">Build more reliable data pipelines with SchemaGuard.</h2>
    <p>Start with the guide, inspect the API, and keep the source code close at hand.</p>
  </div>
  <div class="sg-button-row">
    <a class="sg-button sg-button--primary" href="getting-started/">Read the documentation <span aria-hidden="true">→</span></a>
    <a class="sg-button sg-button--secondary" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard" target="_blank" rel="noopener noreferrer">Explore GitHub <span aria-hidden="true">↗</span></a>
  </div>
</section>
