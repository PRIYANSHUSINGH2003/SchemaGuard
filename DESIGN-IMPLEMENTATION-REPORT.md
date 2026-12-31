# SchemaGuard documentation UI — implementation report

## Overview

Applied a focused production-hardening pass to the supplied SchemaGuard source archive. The design direction remains a restrained graphite/teal developer platform with explicit light and dark palettes. The work prioritizes preserving Zensical's native layout and navigation instead of layering additional shell overrides on top of the theme.

**Important scope note:** this report describes the current working copy. Changes have not been committed, pushed, or deployed. The worktree contains other pre-existing modifications; this report covers only the documentation UI work and its related verification.

## Root causes addressed

- Removed the direct `.md-main__inner` layout declaration found in the separately uploaded CSS revision.
- Removed the desktop sidebar/content `margin-left: auto` compensation selector.
- Removed global `html, body` overflow clipping and the global `.md-grid` width override.
- Consolidated repeated token aliases and reduced-motion declarations.
- Restored the homepage's branded footer by removing `hide: footer` from front matter.
- Added the missing `overrides/main.html` template from the inspected remote source.
- Added `overrides/**` to the documentation workflow path filter so footer/template changes trigger a build.

## Files changed

- `docs/assets/stylesheets/extra.css` — merged token aliases into the primary theme token layer, removed duplicate cascade layers and native shell overrides, consolidated reduced motion, and kept code/table overflow local.
- `docs/index.md` — updated the hero headline, retained the TOC suppression, restored the shared footer, and renamed the six-stage feature area as six core capabilities.
- `overrides/partials/footer.html` — added the PyPI package link and clarified the owner/license credit while preserving native previous/next navigation.
- `overrides/main.html` — restored the remote metadata override in the archive working copy.
- `.github/workflows/docs.yml` — included `overrides/**` in deployment path filters.
- `tests/test_docs_ui.py` — added checks for native shell ownership, theme tokens, homepage workflow markup, visible footer, footer routes, logo and deployment triggers.
- `DESIGN-AUDIT-REPORT.md` — source-backed audit and limitations.
- `DESIGN-IMPLEMENTATION-REPORT.md` — this implementation record.

`zensical.toml` did not need modification: the active stylesheet and theme custom directory were already configured correctly. `docs-polish.css` exists on the inspected remote branch but is not loaded by `zensical.toml`; rather than adding another overlapping cascade layer, the required reading/code/table behavior was retained in the single active stylesheet.

## Homepage

- Updated the headline to “Make Data Quality Observable, Testable, and Reliable.”
- Kept the existing product explanation and real package capabilities.
- Kept the six capability/workflow cards and their documentation entry points.
- Retained the CLI and Python examples after checking the public function signatures.
- Kept sample terminal values explicitly marked as illustrative in the existing showcase.
- Restored the shared footer on the landing page.

## Design system

- Retained the existing dark graphite and clean light palettes.
- Merged alias tokens into the primary `:root`, `default`, and `slate` declarations.
- Reduced duplicate `:root` declarations to one and reduced-motion declarations to one.
- Kept existing typography, surface, border, status and code treatments.
- Did not add external fonts, JavaScript libraries or image dependencies.

## Responsive behavior

- Existing responsive breakpoints and container-aware rules were retained.
- Removed the global grid sizing override and native inner-shell display override.
- Kept `min-width: 0` on content containers and internal overflow on code/table elements.
- Responsive browser behavior was checked after the build at 320, 390, 670, 768, 900 and 1440 CSS pixels. The hero deliberately stacks below tablet widths; at 768 and 900 pixels it stays two-column. No page-level horizontal overflow was observed at these widths.

## Animation

- Existing CSS transitions remain; no animation dependency or custom JavaScript was added.
- Reduced-motion handling is now consolidated into one global media query.
- No entrance animation was added that could hide content or create layout shift.

## Navigation and footer

- Existing navigation structure and native theme features were retained.
- The branded footer is no longer hidden by homepage front matter.
- Footer previous/next links remain conditional on `page.previous_page` and `page.next_page`.
- Added a PyPI link and preserved the project, documentation and license destinations.
- Updated the workflow to rebuild when `overrides/` changes.
- The generated site was inspected in a browser. The native mobile Navigation control was visible and expanded by its button interaction; search and the full keyboard/screen-reader experience were not exhaustively audited.

## Accessibility

- Kept visible focus outlines for links and buttons.
- Kept semantic navigation landmarks and descriptive labels in the footer.
- Preserved reduced-motion support.
- CSS source parsing and static tests passed.
- Full WCAG 2.2 AA, keyboard-only, screen-reader and contrast audits were not run.

## Performance

- No new runtime dependencies, external fonts, images or custom JavaScript were added.
- CSS source reduced repeated token and motion declarations; the stylesheet remains a substantial custom layer and merits a later component-level size review.
- No Lighthouse, LCP, CLS, INP or network-waterfall measurements were possible.

## Tests

| Check | Result |
|---|---|
| `python -m pytest -q` | **42 passed, 2 skipped** |
| CSS parse via `tinycss2` | **260 top-level rules, 0 top-level parse errors** |
| Token declaration count | **1 `:root` block** |
| Reduced-motion declaration count | **1** |
| Native `.md-main__inner` rule | **Absent** |
| Global `.md-grid` rule | **Absent** |
| Global overflow clipping | **Absent** |
| `python -m compileall -q schemaguard_engine tests` | **Passed** |
| `zensical.toml` parse via `tomllib` | **Passed** |
| `python -m ruff check .` | **Passed** |
| `python -m build` | **Not run: `build` module is not installed** |
| `python -m zensical build --clean` | **Passed with no issues** |
| Browser check against generated Zensical site | **Passed: homepage inspected at 1440px; hero measured 954px wide by 610px tall with two columns and no horizontal overflow. Earlier responsive checks also covered narrow widths.** |
| Live site / GitHub Actions deployment verification | **Not verified** |

The two skipped tests require optional Polars and DuckDB. The standalone generated-script CLI test passed when rerun in isolation after timing out during a prior concurrent full-suite run. `pip check` also reports an environment-level conflict: installed MoviePy requires Pillow below 12 while Pillow 12.3.0 is installed; this is unrelated to SchemaGuard's declared dependencies.

## Screenshots

No screenshot files are included in this report. The generated Zensical site was inspected in a genuine browser at desktop width, but the captured preview was not saved as a project artifact.

## Deployment

**Not deployed.** No push, commit, Pages workflow run, or live deployment confirmation was performed. The source ZIP is a local implementation artifact, not evidence that the GitHub repository or public website changed.

## Remaining issues

1. Reconcile this archive with the current GitHub `main` branch before merging; the supplied ZIP was created on 28 Dec and does not include all remote files.
2. Install the project's docs/dev extras in a normal network-enabled environment.
3. Run `zensical build --strict`, serve the generated site, and inspect both themes at mobile/tablet/desktop widths.
4. Verify hamburger/backdrop/search/copy/previous-next behavior in the actual theme.
5. Capture genuine browser screenshots and run Lighthouse/accessibility checks.
6. Push the verified changes through a reviewed branch/PR, then confirm the GitHub Pages workflow and live URL.

## Reproduction commands

```bash
python -m pip install -e ".[dev,docs]"
pytest -q
ruff check .
python -m build
zensical build --strict
python -m http.server 8000 --directory site
```

## Final Verification

- Production pass: added a compatibility strip, realistic profile preview, feature deep-dive sections, a documentation-directory heading, navigation tabs, and tighter 320–360px hero typography.
- Visual pass: upgraded the homepage hero to a restrained graphite/teal engineering surface with a stronger headline, clearer CTA hierarchy, subtle technical grid texture, and balanced evidence panels.
- `python -m zensical build --clean`: **passed; no build issues**.
- `python -m pytest -q tests/test_docs_ui.py`: **16 passed**.
- `python -m pytest -q`: **42 passed, 2 skipped**.
- `python -m pytest -q tests/test_cli.py::test_cli_clean_writes_validated_standalone_script`: **1 passed** when rerun in isolation after its timeout in a prior concurrent full-suite run.
- `python -m ruff check .`: **passed**.
- Latest browser check: at 1440 CSS pixels, hero was 954px wide by 610px tall with 471px/353px columns; the document had no horizontal overflow. Earlier responsive checks measured the hero/capability layouts at 320, 390, 670, 768, and 900 CSS pixels; the 320–670px hero intentionally stacks, while the hero and capability cards remain two-column at 768 and 900px.
- The latest build regenerated `site/`; the earlier reported screenshot files are not present in the current worktree and are not included as evidence here.
- Deployment: not committed or pushed. GitHub Pages deployment remains a separate repository authorization step.
