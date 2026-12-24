---
title: SchemaGuard — Data reliability for Python pipelines
description: Make every data change visible. Profile tabular datasets, review Pandas and Polars cleaning plans, enforce JSON data contracts in CI, and detect schema and population drift.
hide:
  - navigation
  - toc
  - path
  - footer
  - tags
tags:
  - SchemaGuard
  - Python data quality
  - Data reliability
  - Data contracts
  - Pandas
  - Polars
  - DuckDB
  - PSI
---
<div class="sg-home" markdown="block">
<section class="sg-hero" aria-labelledby="sg-hero-title">
<div class="sg-hero-copy">
<div class="sg-eyebrow"><span class="sg-eyebrow-dot" aria-hidden="true"></span> PYTHON DATA RELIABILITY <span class="sg-eyebrow-divider">·</span> v0.1.0 ALPHA</div>
<h1 id="sg-hero-title">Make every data<br><span>change visible.</span></h1>
<p class="sg-hero-lead">Profile tabular datasets, review cleaning plans, enforce JSON data contracts in CI, and detect schema or PSI drift before bad data moves downstream.</p>
<div class="sg-hero-actions">
<a class="sg-btn sg-btn-primary" href="getting-started/">Get Started <span aria-hidden="true">→</span></a>
<a class="sg-btn sg-btn-secondary" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard">View on GitHub <span aria-hidden="true">↗</span></a>
</div>
<div class="sg-install-label">INSTALL THE ENGINE</div>
<div class="sg-install-command"><code>$ pip install "schemaguard-engine[fast,cli]"</code></div>
<div class="sg-compatibility" aria-label="Compatibility and integrations"><span>Python 3.10+</span><i aria-hidden="true"></i><span>DuckDB</span><i aria-hidden="true"></i><span>Pandas</span><i aria-hidden="true"></i><span>Polars</span><i aria-hidden="true"></i><span>JSON Contracts</span><i aria-hidden="true"></i><span>MIT</span></div>
</div>
<div class="sg-hero-preview" aria-label="Illustrative SchemaGuard data quality report">
<article class="sg-console">
<header class="sg-console-header"><div class="sg-window-controls" aria-hidden="true"><b></b><b></b><b></b></div><span class="sg-console-path">schemaguard <span>/</span> profile</span><span class="sg-preview-label">ILLUSTRATIVE PREVIEW</span></header>
<div class="sg-console-body">
<div class="sg-dataset-heading"><div><span class="sg-overline">DATASET OVERVIEW</span><h2>orders.csv</h2></div><span class="sg-file-chip">CSV</span></div>
<div class="sg-metrics">
<div class="sg-metric"><span class="sg-overline">SAMPLED ROWS</span><strong>5,000</strong><small>Example sample</small></div>
<div class="sg-metric"><span class="sg-overline">COLUMNS</span><strong>12</strong><small>Detected fields</small></div>
<div class="sg-metric"><span class="sg-overline">QUALITY SIGNALS</span><strong>03</strong><small>For review</small></div>
</div>
<div class="sg-console-rule"></div>
<div class="sg-results-head"><span>VALIDATION SNAPSHOT</span><span>STATUS</span></div>
<div class="sg-result-row"><span class="sg-status-icon sg-status-pass" aria-hidden="true">✓</span><span class="sg-result-copy"><b>Schema profile</b><small>12/12 columns typed</small></span><span class="sg-state sg-state-pass">PASSED</span></div>
<div class="sg-result-row"><span class="sg-status-icon sg-status-review" aria-hidden="true">!</span><span class="sg-result-copy"><b>Cleaning proposal</b><small>2 steps queued</small></span><span class="sg-state sg-state-review">REVIEW</span></div>
<div class="sg-result-row"><span class="sg-status-icon sg-status-pass" aria-hidden="true">✓</span><span class="sg-result-copy"><b>Contract check</b><small>Null &amp; range gates</small></span><span class="sg-state sg-state-pass">PASSED</span></div>
<div class="sg-console-footer"><span class="sg-footer-lock" aria-hidden="true">◈</span> Review inferred rules before production use.</div>
</div>
</article>
<p class="sg-preview-caption"><span class="sg-caption-mark" aria-hidden="true"></span> Product illustration — not a live dataset or benchmark.</p>
</div>
</section>
<section class="sg-ecosystem" aria-label="Built for your Python data stack">
<p class="sg-ecosystem-label">BUILT FOR YOUR PYTHON DATA STACK</p>
<div class="sg-ecosystem-pills"><span>Python 3.10+</span><span>DuckDB</span><span>Pandas</span><span>Polars</span><span>GitHub Actions</span></div>
</section>
<section class="sg-workflows" aria-labelledby="sg-workflows-title">
<div class="sg-section-heading"><div><p class="sg-section-kicker">THE CORE WORKFLOW</p><h2 id="sg-workflows-title">From first inspection to<br><span>repeatable checks.</span></h2></div><p>One focused Python toolkit for inspecting datasets, reviewing transformations, and making expected data behavior explicit.</p></div>
<div class="sg-feature-grid">
<article class="sg-feature-card"><div class="sg-card-topline"><span class="sg-card-number">01</span><span class="sg-card-icon sg-icon-blue"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"></circle><path d="m16 16 5 5M8 10.8h5.6M10.8 8v5.6"></path></svg></span></div><p class="sg-card-eyebrow">01 / PROFILE</p><h3>See what is in the data.</h3><p class="sg-card-copy">Inspect semantic types, null rates, cardinality, IQR outliers, <code>numeric_text</code>, and heuristic PII or leakage signals.</p><a href="guides/profiling/">Explore profiling <span aria-hidden="true">→</span></a></article>
<article class="sg-feature-card"><div class="sg-card-topline"><span class="sg-card-number">02</span><span class="sg-card-icon sg-icon-violet"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 4h14M5 10h8M5 16h6M16 13l3 3-3 3M19 16h-5"></path></svg></span></div><p class="sg-card-eyebrow">02 / CLEAN</p><h3>Review before transforming.</h3><p class="sg-card-copy">Build ordered, engine-neutral plans with risk, confidence, and rationale. Export standalone Pandas or Polars <code>.py</code> scripts.</p><a href="guides/cleaning/">Explore cleaning plans <span aria-hidden="true">→</span></a></article>
<article class="sg-feature-card"><div class="sg-card-topline"><span class="sg-card-number">03</span><span class="sg-card-icon sg-icon-green"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 4H5v16h14V4h-3M9 3h6v4H9zM8.5 12h7M8.5 16h7"></path></svg></span></div><p class="sg-card-eyebrow">03 / CONTRACTS</p><h3>Make expectations explicit.</h3><p class="sg-card-copy">Create declarative <code>schema.json</code> contracts for types, null thresholds, percentiles, and non-negative bounds, with non-zero CI exit codes.</p><a href="guides/contracts/">Explore data contracts <span aria-hidden="true">→</span></a></article>
<article class="sg-feature-card"><div class="sg-card-topline"><span class="sg-card-number">04</span><span class="sg-card-icon sg-icon-amber"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 18h4l3-6 3 3 3-8 5 2M17 7h4v4"></path></svg></span></div><p class="sg-card-eyebrow">04 / DRIFT</p><h3>Notice what changed.</h3><p class="sg-card-copy">Detect added or removed columns, dtype shifts, null spikes, and PSI distribution bands: <code>&lt;0.10</code>, <code>0.10–0.25</code>, and <code>&gt;=0.25</code>.</p><a href="guides/drift/">Explore drift detection <span aria-hidden="true">→</span></a></article>
</div>
</section>
<section class="sg-showcase-section" aria-labelledby="sg-showcase-title">
<div class="sg-showcase-copy"><p class="sg-section-kicker">PYTHON API / REPEATABLE CI</p><h2 id="sg-showcase-title">Make a contract.<br><span>Check the next batch.</span></h2><p>Profile a trusted reference dataset, save its observed expectations, and check the next batch before it reaches downstream steps.</p><ul class="sg-showcase-points"><li><span>01</span> Deterministic sampling with <code>random_state</code></li><li><span>02</span> Reviewable contracts stored as JSON</li><li><span>03</span> Actionable failures and CI-friendly exit codes</li></ul><a class="sg-text-link" href="api/">Read the Python API <span aria-hidden="true">→</span></a></div>
<div class="sg-showcase-code" markdown="block"><div class="sg-code-window-top"><div class="sg-window-controls" aria-hidden="true"><b></b><b></b><b></b></div><span>validate_batch.py</span><span class="sg-code-lang">PYTHON</span></div>
```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract
report = analyze(
    "reference.csv",
    target="churn",
    n=5_000,
    random_state=42,
)
contract = report.contract()
contract.save("schema.json")
expected = DataContract.load("schema.json")
result = check("incoming.csv", expected)
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```
<div class="sg-code-window-bottom"><span><i aria-hidden="true"></i> Native Zensical code block</span><span>Copy from the code toolbar</span></div>
</div>
</section>
<section class="sg-capability-section" aria-labelledby="sg-capabilities-title">
<div class="sg-section-heading"><div><p class="sg-section-kicker">ENGINEERING CAPABILITIES</p><h2 id="sg-capabilities-title">Useful signals.<br><span>Clear next steps.</span></h2></div><p>Designed to support engineering judgment, not replace it. Results stay inspectable before becoming pipeline rules.</p></div>
<div class="sg-capability-list">
<div class="sg-capability-row"><span class="sg-capability-index">01</span><div><b>Deterministic sampling</b><small>Fixed-seed sampling for repeatable analysis, with a DuckDB fast path for supported source formats when the optional dependency is installed.</small></div><span class="sg-capability-tag">SAMPLING</span></div>
<div class="sg-capability-row"><span class="sg-capability-index">02</span><div><b>Standalone code generation</b><small>Generate Pandas or Polars transformations with embedded rationale and sample-level shape-parity validation.</small></div><span class="sg-capability-tag">CODE GEN</span></div>
<div class="sg-capability-row"><span class="sg-capability-index">03</span><div><b>Contract-based CI gates</b><small>Validate incoming datasets against versionable JSON expectations and use non-zero CLI exit codes for violations.</small></div><span class="sg-capability-tag">CI GATE</span></div>
<div class="sg-capability-row"><span class="sg-capability-index">04</span><div><b>Schema and population drift</b><small>Compare schema changes, null-rate shifts, and PSI distribution screening bands between a reference and current batch.</small></div><span class="sg-capability-tag">PSI DRIFT</span></div>
</div>
</section>
<section class="sg-bottom-cta" aria-labelledby="sg-cta-title"><div class="sg-cta-copy"><p class="sg-section-kicker">START WITH A REFERENCE DATASET</p><h2 id="sg-cta-title">Bring SchemaGuard<br>into your workflow.</h2><p>Install the engine, profile a trusted dataset, and review its contract before validating a new batch.</p></div><div class="sg-cta-action"><div class="sg-cta-install"><code>pip install "schemaguard-engine[cli]"</code></div><a class="sg-btn sg-btn-primary" href="getting-started/">Read the quickstart <span aria-hidden="true">→</span></a></div></section>
<aside class="sg-alpha-note" aria-label="Early alpha disclosure"><span class="sg-alpha-mark" aria-hidden="true">!</span><div><b>Early Alpha · v0.1.0</b><p>PII and leakage signals are heuristic and sample-based. Inferred contracts and generated cleaning scripts require human review and testing before production use. No speed benchmarks are published yet. SchemaGuard is not a DLP control or a production approval system.</p></div><a href="limitations/">Read limitations <span aria-hidden="true">→</span></a></aside>
<section class="sg-doc-hub" aria-labelledby="sg-doc-hub-title"><div class="sg-section-heading"><div><p class="sg-section-kicker">DOCUMENTATION</p><h2 id="sg-doc-hub-title">Find what you need.</h2></div><p>Get set up, understand each workflow, and explore the public Python API.</p></div><div class="sg-doc-grid">
<a href="getting-started/"><span class="sg-doc-number">01</span><b>Get Started</b><small>Install the package and run your first profile.</small><em aria-hidden="true">↗</em></a>
<a href="guides/profiling/"><span class="sg-doc-number">02</span><b>Profiling Guide</b><small>Explore statistics, semantic types, and warnings.</small><em aria-hidden="true">↗</em></a>
<a href="guides/cleaning/"><span class="sg-doc-number">03</span><b>Cleaning Guide</b><small>Review operations and generated scripts.</small><em aria-hidden="true">↗</em></a>
<a href="guides/contracts/"><span class="sg-doc-number">04</span><b>Contract Guide</b><small>Save schema expectations and validate batches.</small><em aria-hidden="true">↗</em></a>
<a href="guides/drift/"><span class="sg-doc-number">05</span><b>Drift Guide</b><small>Compare schemas and population distributions.</small><em aria-hidden="true">↗</em></a>
<a href="api/"><span class="sg-doc-number">06</span><b>Python API</b><small>Explore analyze, clean, check, compare, and result objects.</small><em aria-hidden="true">↗</em></a>
</div></section>
<footer class="sg-home-footer"><a class="sg-footer-brand" href="./"><span class="sg-footer-mark" aria-hidden="true">S</span><span><b>SchemaGuard</b><small>Data reliability for Python pipelines.</small></span></a><nav aria-label="Project links"><a href="getting-started/">Docs</a><a href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard">Source Code</a><a href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard/issues">Issues</a><a href="https://pypi.org/project/schemaguard-engine/">PyPI</a><a href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard/blob/main/LICENSE">MIT License</a></nav></footer>
<p class="sg-search-index">Search the API and ecosystem: <code>analyze</code>, <code>ProfileReport</code>, <code>DataContract</code>, <code>check</code>, <code>clean</code>, <code>compare</code>, <code>Polars</code>, <code>Pandas</code>, <code>DuckDB</code>, <code>random_state</code>, <code>PII</code>, <code>numeric_text</code>, <code>PSI</code>, <code>DriftReport</code>, and <code>sguard</code>.</p>
</div>
