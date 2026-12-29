---
hide:
  - toc
  - footer
---

<div class="sg-hero" role="region" aria-labelledby="sg-home-title">
  <div class="sg-hero__copy">
    <span class="sg-pill"><span class="sg-pill__dot"></span> v0.1.0 Alpha <span aria-hidden="true">·</span> Python 3.10+ <span aria-hidden="true">·</span> MIT License</span>
    <p class="sg-eyebrow">Data contracts · Pipeline reliability · Python</p>
    <h1 id="sg-home-title">Trust the data contract.<br><span class="sg-gradient-text">Catch drift before production.</span></h1>
    <p class="sg-hero__lede">Profile tabular data with deterministic sampling and optional DuckDB acceleration. Generate reviewable Pandas or Polars cleaning code, turn observed schemas into portable JSON contracts, and make data checks part of CI.</p>
    <div class="sg-button-row">
      <a class="sg-button sg-button--primary" href="getting-started/">Get Started <span aria-hidden="true">→</span></a>
      <a class="sg-button sg-button--glass" href="#quickstart">30-Second Quickstart</a>
      <a class="sg-button sg-button--glass" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard" target="_blank" rel="noopener">GitHub Source <span aria-hidden="true">↗</span></a>
    </div>
    <div class="sg-hero__meta">
      <span>Local-first workflow</span>
      <span>Portable JSON contracts</span>
      <span>No hosted service required</span>
    </div>
  </div>

  <div class="sg-hero__showcase" aria-label="SchemaGuard contract check example">
    <div class="sg-terminal">
      <div class="sg-terminal__topbar">
        <span class="sg-terminal__chrome" aria-hidden="true"><i></i><i></i><i></i></span>
        <span class="sg-terminal__title">pipeline / illustrative CLI session</span>
        <span class="sg-terminal__title">zsh</span>
      </div>
      <div class="sg-terminal__body">
        <div class="sg-terminal__status"><span class="sg-status-dot"></span> CI GATE ACTIVE</div>
        <div class="sg-terminal__line"><span class="sg-terminal__prompt">$</span><span class="sg-terminal__command">sguard check reference.csv --contract schema.json</span></div>
        <div class="sg-terminal__line sg-terminal__line--meta"><span class="sg-terminal__muted">Rows checked: 12,480</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__chip sg-terminal__chip--pass">PASS</span><span>Data contract satisfied</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__prompt">$</span><span class="sg-terminal__command">sguard analyze incoming.csv</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__chip sg-terminal__chip--warn">WARN</span><span>Potential PII signal · review column</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__prompt">$</span><span class="sg-terminal__command">sguard drift baseline.csv incoming.csv</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__chip sg-terminal__chip--drift">DRIFT 0.28</span><span>transaction_value · major</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__prompt">$</span><span class="sg-terminal__command">sguard check incoming.csv --contract schema.json</span></div>
        <div class="sg-terminal__line sg-terminal__line--meta"><span class="sg-terminal__muted">Rows checked: 12,480</span></div>
        <div class="sg-terminal__line"><span class="sg-terminal__chip sg-terminal__chip--exit">EXIT 1</span><span>Null rate exceeds contract limit</span></div>
        <div class="sg-terminal__line sg-terminal__line--meta"><span class="sg-terminal__muted">Process finished · non-zero exit status</span></div>
      </div>
    </div>
    <div class="sg-contract-card">
      <div class="sg-contract-card__head">
        <span class="sg-contract-card__label">schema.json</span>
        <span class="sg-contract-card__version">CONTRACT v1</span>
      </div>
      <pre><code>{
  <span class="sg-contract-card__keys">"version"</span>: <span class="sg-contract-card__number">1</span>,
  <span class="sg-contract-card__keys">"source_rows"</span>: <span class="sg-contract-card__number">125000</span>,
  <span class="sg-contract-card__keys">"columns"</span>: {
    <span class="sg-contract-card__keys">"order_id"</span>: {
      <span class="sg-contract-card__keys">"type"</span>: <span class="sg-contract-card__value">"integer"</span>,
      <span class="sg-contract-card__keys">"max_null_percentage"</span>: <span class="sg-contract-card__number">0.0</span>
    }
  }
}</code></pre>
    </div>
  </div>
</div>

<p class="sg-section-kicker">A better boundary between data and production</p>
<h2>Why SchemaGuard?</h2>
<p class="sg-section-intro">Data checks should be understandable, reviewable, and close to the code that ships them. SchemaGuard gives Python teams a practical middle ground.</p>

<div class="sg-compare" aria-label="Data validation approaches compared">
  <article class="sg-compare-card">
    <span class="sg-compare-card__label">01 / Ad-hoc scripts</span>
    <h3>Easy to start. Hard to trust.</h3>
    <p>One-off null checks and scattered transforms drift apart. Edge cases slip through, and silent type or missing-value changes can reach downstream jobs.</p>
  </article>
  <article class="sg-compare-card">
    <span class="sg-compare-card__label">02 / Heavy suites</span>
    <h3>Powerful, with more to operate.</h3>
    <p>Large platforms can bring services, configuration surfaces, and operational overhead that are disproportionate to a focused Python pipeline.</p>
  </article>
  <article class="sg-compare-card sg-compare-card--featured">
    <span class="sg-compare-card__label">03 / SchemaGuard</span>
    <h3>Reliability that stays close to code.</h3>
    <p>Optional DuckDB acceleration, reviewable Python code generation, and portable JSON contracts that can run locally or in your existing CI workflow.</p>
  </article>
</div>

<p class="sg-section-kicker">From raw source to a repeatable gate</p>
<h2>The pipeline, at a glance</h2>
<p class="sg-section-intro">One profile can inform a cleaning plan and a contract. A stable reference can be compared with a new batch to surface schema and population changes.</p>

<div class="sg-pipeline" role="group" aria-label="SchemaGuard data reliability pipeline" style="display: flex; flex-direction: column; gap: 0; padding: 1.5rem;">
  <!-- ROW 1: 01 -> 02 -> 03 -->
  <div class="sg-pipeline__top" style="display: flex; align-items: stretch; justify-content: space-between; gap: 0.75rem; width: 100%;">
    <article class="sg-pipeline-node sg-pipeline-node--source" style="flex: 1; min-width: 0; margin: 0;">
      <span class="sg-pipeline-node__step">01 / SOURCE</span>
      <strong>Source</strong>
      <small>CSV · Parquet · JSON · DataFrame</small>
    </article>

    <div style="display: flex; align-items: center; justify-content: center; flex-shrink: 0; width: 2.25rem; color: #64748b;" aria-hidden="true">
      <svg viewBox="0 0 36 18" style="width: 32px; height: 16px; transform: none !important; overflow: visible;">
        <path d="M2 9h28m-6-5 6 5-6 5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </div>

    <article class="sg-pipeline-node sg-pipeline-node--sampler" style="flex: 1; min-width: 0; margin: 0;">
      <span class="sg-pipeline-node__step">02 / SAMPLE</span>
      <strong>Deterministic Sampler</strong>
      <small>Repeatable, bounded sampling</small>
    </article>

    <div style="display: flex; align-items: center; justify-content: center; flex-shrink: 0; width: 2.25rem; color: #64748b;" aria-hidden="true">
      <svg viewBox="0 0 36 18" style="width: 32px; height: 16px; transform: none !important; overflow: visible;">
        <path d="M2 9h28m-6-5 6 5-6 5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </div>

    <article class="sg-pipeline-node sg-pipeline-node--profile" style="flex: 1; min-width: 0; margin: 0;">
      <span class="sg-pipeline-node__step">03 / PROFILE</span>
      <strong>Schema &amp; Risk Profiler</strong>
      <small>Types · nulls · PII signals · leakage</small>
    </article>
  </div>

  <!-- WIRE 1: 03 / PROFILE (x=850) branches down to 04A (x=300) and 04B (x=700) -->
  <div class="sg-pipeline__branch-wire" aria-hidden="true" style="width: 100%; height: 56px; display: block; line-height: 0;">
    <svg viewBox="0 0 1000 56" preserveAspectRatio="none" style="width: 100%; height: 56px; display: block; overflow: visible;">
      <path d="M850 0 V24 H300 V48 M850 24 H700 V48" fill="none" stroke="#94a3b8" stroke-width="1.75" vector-effect="non-scaling-stroke"/>
      <polygon points="300,54 294,45 306,45" fill="#94a3b8"/>
      <polygon points="700,54 694,45 706,45" fill="#94a3b8"/>
    </svg>
  </div>

  <!-- ROW 2: 04A (centered at 30%) & 04B (centered at 70%) -->
  <div class="sg-pipeline__branches" style="display: flex; justify-content: center; gap: 4%; width: 100%; margin: 0;">
    <article class="sg-pipeline-node sg-pipeline-node--clean" style="width: 36%; max-width: 360px; margin: 0;">
      <span class="sg-pipeline-node__step">04A / CLEANING CODEGEN</span>
      <strong>Cleaning Codegen</strong>
      <small>Reviewable Pandas / Polars scripts</small>
    </article>
    <article class="sg-pipeline-node sg-pipeline-node--contract" style="width: 36%; max-width: 360px; margin: 0;">
      <span class="sg-pipeline-node__step">04B / CONTRACT GATE</span>
      <strong>JSON DataContract CI Gate</strong>
      <small>Versionable rules · pass / fail exit status</small>
    </article>
  </div>

  <!-- WIRE 2: 04A (x=300) & 04B (x=700) merge into 05 / DRIFT (x=500) -->
  <div class="sg-pipeline__merge-wire" aria-hidden="true" style="width: 100%; height: 56px; display: block; line-height: 0;">
    <svg viewBox="0 0 1000 56" preserveAspectRatio="none" style="width: 100%; height: 56px; display: block; overflow: visible;">
      <path d="M300 0 V24 H500 V48 M700 0 V24 H500" fill="none" stroke="#94a3b8" stroke-width="1.75" vector-effect="non-scaling-stroke"/>
      <polygon points="500,54 494,45 506,45" fill="#94a3b8"/>
    </svg>
  </div>

  <!-- ROW 3: 05 / DRIFT (centered at 50%) -->
  <div class="sg-pipeline__result" style="display: flex; justify-content: center; width: 100%; margin: 0;">
    <article class="sg-pipeline-node sg-pipeline-node--drift" style="width: 44%; max-width: 440px; margin: 0; text-align: center;">
      <span class="sg-pipeline-node__step">05 / DRIFT</span>
      <strong>PSI Drift Engine</strong>
      <small>Schema changes · null-rate shifts · population drift</small>
    </article>
  </div>
</div>


<p class="sg-pipeline-caption">DuckDB is an optional file-scan fast path. Pandas provides the core DataFrame and fallback path; Polars is an optional cleaning-code target.</p>

<p class="sg-section-kicker">Six practical stages</p>
<h2>From first look to automated checks</h2>
<p class="sg-section-intro">Each stage creates an artifact your team can inspect, test, version, or use in the next step.</p>

<div class="sg-bento" aria-label="SchemaGuard six-stage workflow">
  <article class="sg-bento-card sg-bento-card--span-2">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3.5 5.5h17M6 12h12m-9.5 6.5h7"/><circle cx="8" cy="5.5" r="1.5"/><circle cx="15.5" cy="12" r="1.5"/><circle cx="10" cy="18.5" r="1.5"/></svg></span>
      <span class="sg-step-number">01 / PROFILE</span>
    </div>
    <h3>See what is actually in the data.</h3>
    <p>Inspect schema, missingness, cardinality, numeric outliers, messy numeric text, duplicates, and heuristic PII or leakage signals.</p>
    <a class="sg-card-link" href="guides/profiling/">Explore profiling guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 5.5h14M5 12h14M5 18.5h8"/><path d="m16 16.5 2 2 3.5-4"/></svg></span>
      <span class="sg-step-number">02 / PLAN</span>
    </div>
    <h3>Make remediation explicit.</h3>
    <p>Turn detected issues into ordered proposals tagged with risk, confidence, and a human-readable reason.</p>
    <a class="sg-card-link" href="guides/cleaning/">Explore cleaning guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m8.5 7-5 5 5 5M15.5 7l5 5-5 5M13.5 4l-3 16"/></svg></span>
      <span class="sg-step-number">03 / GENERATE</span>
    </div>
    <h3>Keep the transformation reviewable.</h3>
    <p>Generate standalone Pandas or Polars scripts, with sample-based parity checks before you save the artifact.</p>
    <a class="sg-card-link" href="guides/cleaning/">Explore code generation</a>
  </article>

  <article class="sg-bento-card sg-bento-card--span-2">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3 20 6v5.5c0 4.8-2.8 7.8-8 9.5-5.2-1.7-8-4.7-8-9.5V6l8-3Z"/><path d="m8 12 2.5 2.5L16.5 9"/></svg></span>
      <span class="sg-step-number">04 / CONTRACT</span>
    </div>
    <h3>Turn observed expectations into a gate.</h3>
    <p>Save a JSON contract, review its null tolerances, bounds, and categories, then validate incoming batches with a non-zero exit code on failure.</p>
    <a class="sg-card-link" href="guides/contracts/">Explore contracts guide</a>
  </article>

  <article class="sg-bento-card sg-bento-card--span-2">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3.5 18.5h17M5 15l4-4 3 2 6-7"/><path d="M15 6h3v3"/></svg></span>
      <span class="sg-step-number">05 / DETECT DRIFT</span>
    </div>
    <h3>Compare against a known baseline.</h3>
    <p>Find added or removed columns, inferred type changes, null-rate increases, and distribution movement through PSI.</p>
    <a class="sg-card-link" href="guides/drift/">Explore drift guide</a>
  </article>

  <article class="sg-bento-card">
    <div class="sg-bento-card__top">
      <span class="sg-icon-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m7 7-4 5 4 5M17 7l4 5-4 5M13.5 4l-3 16"/></svg></span>
      <span class="sg-step-number">06 / AUTOMATE</span>
    </div>
    <h3>Put the check where code ships.</h3>
    <p>Run the same contract locally, from Python, or as a CI step in the pipeline you already use.</p>
    <a class="sg-card-link" href="getting-started/">Get started</a>
  </article>
</div>

<h2 id="quickstart">The 30-second quickstart</h2>
<p class="sg-section-intro">Install the piece you need, then profile, clean, create a contract, and gate the next batch. The optional extras add acceleration and the terminal interface.</p>

=== "pip"

    ```bash
    python -m pip install "schemaguard-engine[fast,cli]"
    ```

=== "uv"

    ```bash
    uv pip install "schemaguard-engine[fast,cli]"
    ```

=== "CLI"

    ```bash
    sguard analyze orders.csv --target churn
    sguard clean orders.csv --engine pandas -o clean_orders.py
    sguard contract orders.csv -o schema.json
    sguard check next_batch.csv --contract schema.json
    ```

=== "Contributor"

    ```bash
    git clone https://github.com/PRIYANSHUSINGH2003/SchemaGuard.git
    cd SchemaGuard
    python -m pip install -e ".[dev,fast,cli,docs]"
    ruff check .
    pytest
    zensical build --clean
    ```

<p class="sg-code-note">A single Python workflow · local files · review before production</p>

```python
from schemaguard_engine import analyze, check, clean
from schemaguard_engine.contract import DataContract

# 1. Profile a trusted reference batch.
report = analyze("orders.csv", n=5_000, random_state=42)
print(report.overview)

# 2. Generate a standalone cleaner to inspect and commit.
artifact = clean("orders.csv", engine="pandas", validate=True)
artifact.save("clean_orders.py")

# 3. Persist the observed contract.
contract = report.contract()
contract.save("contracts/orders-v1.json")

# 4. Gate a later batch.
expected = DataContract.load("contracts/orders-v1.json")
result = check("incoming_orders.csv", expected)
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

!!! warning "Alpha status: make the final call with domain knowledge"

    SchemaGuard is an early-stage project (`0.1.x`). PII and target-leakage detection are heuristic screens, inferred contracts capture observed sample behavior rather than business intent, and generated cleaning operations must be reviewed before production use. Read the [known limitations](limitations/) before enforcing a new contract, and see [how to contribute](contributing/) to help improve the project.

<div class="sg-button-row">
  <a class="sg-button sg-button--primary" href="getting-started/">Read the getting started guide <span aria-hidden="true">→</span></a>
  <a class="sg-button sg-button--glass" href="api/">Explore the Python API</a>
</div>
