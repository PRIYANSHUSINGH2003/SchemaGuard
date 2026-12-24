<div class="sg-home">
  <section class="sg-hero" aria-labelledby="sg-hero-title">
    <div class="sg-hero-copy">
      <div class="sg-eyebrow"><span class="sg-eyebrow-mark"></span> PYTHON DATA RELIABILITY</div>
      <h1 id="sg-hero-title">Make data quality<br><span>part of the pipeline.</span></h1>
      <p class="sg-hero-lead">Profile datasets, review cleaning proposals, version data contracts, and catch schema or population drift before it reaches the next stage of your workflow.</p>
      <div class="sg-actions">
        <a class="sg-button sg-button-primary" href="getting-started/">Start building <span aria-hidden="true">→</span></a>
        <a class="sg-button sg-button-secondary" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard">Explore the source <span aria-hidden="true">↗</span></a>
      </div>
      <div class="sg-hero-meta">
        <span>Python 3.10+</span>
        <span>Pandas + Polars</span>
        <span>CI-ready contracts</span>
      </div>
    </div>

    <div class="sg-hero-visual" aria-label="Illustrative SchemaGuard workflow preview">
      <div class="sg-visual-glow"></div>
      <div class="sg-preview-card">
        <div class="sg-preview-topbar">
          <div class="sg-window-dots"><i></i><i></i><i></i></div>
          <span>SCHEMAGUARD / PROFILE</span>
          <span class="sg-preview-status"><b></b> SAMPLE</span>
        </div>
        <div class="sg-preview-body">
          <div class="sg-preview-heading">
            <div>
              <span class="sg-preview-label">DATASET OVERVIEW</span>
              <strong>orders.csv</strong>
            </div>
            <span class="sg-preview-tag">ILLUSTRATIVE</span>
          </div>
          <div class="sg-metric-grid">
            <div class="sg-metric"><span>ROWS SAMPLED</span><strong>5,000</strong><small>Example run</small></div>
            <div class="sg-metric"><span>COLUMNS</span><strong>12</strong><small>Detected fields</small></div>
            <div class="sg-metric"><span>NULL SIGNALS</span><strong>03</strong><small>Review suggested</small></div>
          </div>
          <div class="sg-preview-divider"></div>
          <div class="sg-preview-section-title"><span>QUALITY SIGNALS</span><span>REVIEW QUEUE</span></div>
          <div class="sg-signal-row"><span class="sg-signal-icon sg-signal-blue">↗</span><span><b>Schema profile</b><small>Types, missingness, cardinality</small></span><em>Profiled</em></div>
          <div class="sg-signal-row"><span class="sg-signal-icon sg-signal-amber">!</span><span><b>Cleaning proposal</b><small>Risk-tagged, reviewable steps</small></span><em class="sg-signal-review">Review</em></div>
          <div class="sg-signal-row"><span class="sg-signal-icon sg-signal-green">✓</span><span><b>Contract check</b><small>Expected schema and thresholds</small></span><em>Ready</em></div>
          <div class="sg-preview-footer"><span class="sg-footer-pulse"></span> Human review stays in control <span>·</span> No automatic verdicts</div>
        </div>
      </div>
      <div class="sg-float-note"><span class="sg-float-note-icon">⌁</span><span><b>Built for Python workflows</b><small>Local analysis · Versioned rules · CI checks</small></span></div>
    </div>
  </section>

  <div class="sg-trust-strip">
    <span>DESIGNED FOR PRACTICAL DATA WORK</span>
    <div><b>PYTHON</b><i></i><b>PANDAS</b><i></i><b>POLARS</b><i></i><b>DUCKDB</b><i></i><b>GITHUB ACTIONS</b></div>
  </div>

  <section class="sg-section-intro">
    <div class="sg-section-kicker">FROM RAW DATA TO REPEATABLE CHECKS</div>
    <h2>A workflow you can inspect.<br><span>And trust enough to review.</span></h2>
    <p>SchemaGuard turns dataset observations into artifacts your team can read, test, version, and run again.</p>
  </section>

  <section class="sg-workflow-grid" aria-label="SchemaGuard workflow">
    <article class="sg-workflow-card">
      <div class="sg-card-top"><span class="sg-step-number">01</span><span class="sg-card-symbol sg-symbol-blue">⌕</span></div>
      <h3>Profile</h3>
      <p>Inspect column types, missing values, cardinality, outliers, messy numeric text, and heuristic privacy signals.</p>
      <a href="guides/profiling/">Explore profiling <span aria-hidden="true">→</span></a>
    </article>
    <article class="sg-workflow-card">
      <div class="sg-card-top"><span class="sg-step-number">02</span><span class="sg-card-symbol sg-symbol-violet">↳</span></div>
      <h3>Review</h3>
      <p>Turn detected issues into ordered cleaning proposals with risk levels, confidence, and plain-language rationale.</p>
      <a href="guides/cleaning/">Explore cleaning <span aria-hidden="true">→</span></a>
    </article>
    <article class="sg-workflow-card">
      <div class="sg-card-top"><span class="sg-step-number">03</span><span class="sg-card-symbol sg-symbol-green">{ }</span></div>
      <h3>Contract</h3>
      <p>Save expected data behavior as JSON and check incoming batches against types, null rates, and constraints.</p>
      <a href="guides/contracts/">Explore contracts <span aria-hidden="true">→</span></a>
    </article>
    <article class="sg-workflow-card">
      <div class="sg-card-top"><span class="sg-step-number">04</span><span class="sg-card-symbol sg-symbol-amber">⌁</span></div>
      <h3>Detect drift</h3>
      <p>Compare schemas, missingness, and population distributions to make changes visible between datasets.</p>
      <a href="guides/drift/">Explore drift <span aria-hidden="true">→</span></a>
    </article>
  </section>

  <section class="sg-code-section">
    <div class="sg-code-copy">
      <div class="sg-section-kicker">A SMALL, REVIEWABLE API</div>
      <h2>From a dataset<br>to a contract.</h2>
      <p>Start with a profile. Save the observed contract. Check the next batch and let your pipeline decide what to do when a rule fails.</p>
      <a class="sg-inline-link" href="getting-started/">Follow the quickstart <span aria-hidden="true">→</span></a>
    </div>
    <div class="sg-code-card">
      <div class="sg-code-card-header"><span class="sg-code-lights"><i></i><i></i><i></i></span><span>contract_check.py</span><span class="sg-code-language">PYTHON</span></div>
      <pre><code><span class="sg-code-muted"># Profile a reference dataset</span>
<span class="sg-code-keyword">from</span> schemaguard_engine <span class="sg-code-keyword">import</span> analyze, check
<span class="sg-code-keyword">from</span> schemaguard_engine.contract <span class="sg-code-keyword">import</span> DataContract

report = analyze(<span class="sg-code-string">"reference.csv"</span>)
contract = report.contract()
contract.save(<span class="sg-code-string">"schema.json"</span>)

<span class="sg-code-muted"># Validate the next incoming batch</span>
expected = DataContract.load(<span class="sg-code-string">"schema.json"</span>)
result = check(<span class="sg-code-string">"incoming.csv"</span>, expected)

<span class="sg-code-keyword">if not</span> result.ok:
    <span class="sg-code-keyword">raise</span> SystemExit(
        <span class="sg-code-string">"Contract failed: "</span> + <span class="sg-code-string">"; "</span>.join(result.failures)
    )</code></pre>
      <div class="sg-code-card-footer"><span><b></b> Example workflow</span><span>Review thresholds before enforcing</span></div>
    </div>
  </section>

  <section class="sg-capabilities">
    <div class="sg-section-intro sg-section-intro-compact">
      <div class="sg-section-kicker">CAPABILITIES</div>
      <h2>Useful signals.<br><span>Practical engineering outputs.</span></h2>
    </div>
    <div class="sg-capability-list">
      <div><span class="sg-capability-index">A</span><span><b>Deterministic sampling</b><small>Repeatable samples across supported file inputs and in-memory DataFrames.</small></span></div>
      <div><span class="sg-capability-index">B</span><span><b>Standalone cleaning code</b><small>Generate Pandas or Polars scripts with an inspectable plan and sample parity validation.</small></span></div>
      <div><span class="sg-capability-index">C</span><span><b>Contract-based CI checks</b><small>Validate incoming batches and return actionable failures with non-zero CLI exit status.</small></span></div>
      <div><span class="sg-capability-index">D</span><span><b>Schema and population drift</b><small>Compare added or removed fields, type changes, null-rate changes, and PSI signals.</small></span></div>
    </div>
  </section>

  <section class="sg-bottom-cta">
    <div>
      <div class="sg-section-kicker">READY TO TAKE A CLOSER LOOK?</div>
      <h2>Make your next data change<br>an intentional one.</h2>
      <p>Start with the installation guide, then build a profile and your first data contract.</p>
    </div>
    <div class="sg-bottom-actions">
      <a class="sg-button sg-button-light" href="getting-started/">Read the quickstart <span aria-hidden="true">→</span></a>
      <a class="sg-bottom-github" href="https://github.com/PRIYANSHUSINGH2003/SchemaGuard">View repository ↗</a>
    </div>
  </section>

  <p class="sg-project-note"><strong>Project status:</strong> SchemaGuard is an early-alpha project (0.1.x). PII and leakage detection are heuristic, sample-based signals. Inferred contracts and generated cleaning steps need domain review and testing before production use. Read the <a href="limitations/">limitations and safe-use notes</a>.</p>
</div>

---

## Documentation

<div class="sg-doc-links">
  <a href="getting-started/"><span>01</span><b>Get started</b><small>Install SchemaGuard and run your first profile.</small><em>→</em></a>
  <a href="guides/profiling/"><span>02</span><b>Profiling guide</b><small>Understand schema, quality, and risk signals.</small><em>→</em></a>
  <a href="guides/cleaning/"><span>03</span><b>Cleaning guide</b><small>Review and generate reproducible transformations.</small><em>→</em></a>
  <a href="guides/contracts/"><span>04</span><b>Contract guide</b><small>Define and enforce expected data behavior.</small><em>→</em></a>
  <a href="guides/drift/"><span>05</span><b>Drift guide</b><small>Compare schemas and population distributions.</small><em>→</em></a>
  <a href="api/"><span>06</span><b>API reference</b><small>Explore public functions and result objects.</small><em>→</em></a>
</div>
