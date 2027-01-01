"""Static regression checks for SchemaGuard's Zensical documentation UI.

These checks intentionally avoid browser-specific assumptions. They validate the
source assets that are shipped to Zensical and catch broken local references,
invalid CSS tokens, malformed authored HTML, and accidental high z-index layers.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import tinycss2

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CSS_FILES = [DOCS / "assets/stylesheets/extra.css"]
MARKDOWN_FILES = sorted(DOCS.rglob("*.md"))
VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


class StructureParser(HTMLParser):
    """Small strict stack checker for authored HTML fragments in Markdown."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        return

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_ELEMENTS:
            self.errors.append(f"void element </{tag}> must not have an end tag")
            return
        if not self.stack:
            self.errors.append(f"unexpected closing tag </{tag}>")
            return
        if self.stack[-1] != tag:
            self.errors.append(
                f"closing tag </{tag}> does not match open <{self.stack[-1]}>{self.stack[-1]}"
            )
            return
        self.stack.pop()


def _strip_fenced_code(text: str) -> str:
    return re.sub(r"(?ms)^(```|~~~).*?^\1\s*$", "", text)


def _local_target(source: Path, raw_url: str) -> tuple[Path, str] | None:
    parsed = urlsplit(raw_url.strip())
    if parsed.scheme or parsed.netloc or raw_url.startswith(("mailto:", "tel:", "data:")):
        return None
    path = unquote(parsed.path)
    fragment = unquote(parsed.fragment)
    if not path:
        return source, fragment
    base = (source.parent / path).resolve()
    candidates = [base]
    if base.suffix == "":
        candidates.extend([base.with_suffix(".md"), base / "index.md"])
    for candidate in candidates:
        if candidate.is_file() and candidate.is_relative_to(ROOT):
            return candidate, fragment
    return base, fragment


def _collect_links(markdown: str) -> list[str]:
    markdown = _strip_fenced_code(markdown)
    links = re.findall(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+['\"][^)]*['\"])?\)", markdown)
    links.extend(re.findall(r"\bhref\s*=\s*['\"]([^'\"]+)['\"]", markdown))
    return links


def _anchors(path: Path) -> set[str]:
    text = _strip_fenced_code(path.read_text(encoding="utf-8"))
    ids = set(re.findall(r"\bid\s*=\s*['\"]([^'\"]+)['\"]", text))
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+)$", text):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).strip().replace(" ", "-")
        ids.add(slug)
    return ids


def test_all_local_documentation_links_resolve() -> None:
    broken: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}
    for source in MARKDOWN_FILES:
        for url in _collect_links(source.read_text(encoding="utf-8")):
            target = _local_target(source, url)
            if target is None:
                continue
            target_path, fragment = target
            if not target_path.is_file():
                broken.append(f"{source.relative_to(ROOT)} -> {url}")
                continue
            if fragment:
                anchors = anchor_cache.setdefault(target_path, _anchors(target_path))
                if fragment not in anchors:
                    broken.append(f"{source.relative_to(ROOT)} -> {url} (missing anchor #{fragment})")
    assert not broken, "Broken local documentation links:\n" + "\n".join(broken)


def test_no_high_z_index_leaks_into_site_chrome() -> None:
    leaks: list[str] = []
    for css_path in CSS_FILES:
        css = css_path.read_text(encoding="utf-8")
        for match in re.finditer(r"(?i)\bz-index\s*:\s*(-?\d+)", css):
            value = int(match.group(1))
            if value >= 3:
                line = css.count("\n", 0, match.start()) + 1
                leaks.append(f"{css_path.relative_to(ROOT)}:{line}: z-index {value}")
    assert not leaks, "High z-index declarations (>= 3) found:\n" + "\n".join(leaks)


def test_stylesheets_parse_without_css_errors() -> None:
    for css_path in CSS_FILES:
        rules = tinycss2.parse_stylesheet(
            css_path.read_text(encoding="utf-8"), skip_comments=True, skip_whitespace=True
        )
        errors = [rule for rule in rules if rule.type == "error"]
        assert not errors, f"CSS parse errors in {css_path}: {errors}"


def test_authored_html_fragments_are_balanced() -> None:
    malformed: list[str] = []
    for markdown_path in MARKDOWN_FILES:
        content = _strip_fenced_code(markdown_path.read_text(encoding="utf-8"))
        content = re.sub(r"`[^`]*`", "", content)
        if "<" not in content:
            continue
        parser = StructureParser()
        parser.feed(content)
        parser.close()
        if parser.errors or parser.stack:
            malformed.append(
                f"{markdown_path.relative_to(ROOT)}: errors={parser.errors}, open={parser.stack}"
            )
    assert not malformed, "Malformed authored HTML:\n" + "\n".join(malformed)


def test_pipeline_connectors_have_explicit_visible_path_rules() -> None:
    css = "\n".join(path.read_text(encoding="utf-8") for path in CSS_FILES)
    assert ".sg-pipeline__arrow path" in css
    assert ".sg-pipeline__branch-wire svg path" in css
    assert ".sg-pipeline__merge-wire svg path" in css
    assert ".sg-pipeline__arrow" in css
    assert "stroke: var(--sg-cyan)" in css
    assert "transform: rotate(90deg)" in css


def test_guide_pages_use_shared_step_and_callout_system() -> None:
    for name in ("profiling.md", "cleaning.md", "drift.md"):
        content = (DOCS / "guides" / name).read_text(encoding="utf-8")
        assert 'class="sg-eyebrow"' in content
        assert 'class="sg-step-badge"' in content
        assert 'class="sg-guide-callout' in content


def test_theme_override_preserves_page_navigation_and_owner_credit() -> None:
    config = tomllib.loads((ROOT / "zensical.toml").read_text(encoding="utf-8"))
    assert config["project"]["theme"]["custom_dir"] == "overrides"

    footer = (ROOT / "overrides" / "partials" / "footer.html").read_text(encoding="utf-8")
    assert '<footer class="md-footer">' in footer
    assert "page.previous_page" in footer
    assert "page.next_page" in footer
    assert 'class="md-footer__inner md-grid"' in footer
    assert 'class="md-footer__link md-footer__link--prev"' in footer
    assert 'class="md-footer__link md-footer__link--next"' in footer
    assert "md-footer-meta md-typeset" in footer
    assert "Priyanshu Singh" in footer
    assert "SchemaGuard v0.1.0a2 Alpha" in footer
    assert "Built with" in footer and "Zensical" in footer


def test_homepage_uses_one_responsive_layout_system() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    assert "@media screen and (min-width: 1220px)" in css
    assert re.search(
        r"@media screen and \(min-width: 1220px\)\s*\{\s*/\*[^*]*\*/\s*\.md-grid\s*\{\s*max-width:\s*88rem;",
        css,
    )
    assert "@media screen and (max-width: 1023px)" in css
    assert "@media screen and (max-width: 760px)" in css
    assert "@media screen and (max-width: 360px)" in css
    assert ".md-typeset .sg-pipeline__top > .sg-pipeline__arrow" in css
    assert ".md-typeset .sg-compare-card:last-child" in css
    assert ".md-typeset .sg-bento-card--span-2" in css
    assert ".md-typeset pre" in css
    assert "overflow-x: auto" in css
    assert "--sg-subtle: #5f7086" in css
    assert "grid-template-columns: minmax(0, 1fr)" in css
    assert "flex: 1 1 calc(50% - 0.55rem)" in css
    assert not re.search(
        r"body:has\(\.sg-hero\)\s+\.md-main__inner\s*\{[^}]*display\s*:\s*block",
        css,
        flags=re.S,
    )


def test_mobile_layout_adds_gutters_and_reflows_the_profile_preview() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    assert "@media screen and (max-width: 760px)" in css
    assert "padding-inline: clamp(0.75rem, 3.8vw, 1rem)" in css
    assert "@media screen and (max-width: 430px)" in css
    assert ".sg-product-panel__table-head" in css
    assert ".sg-product-panel__row span:nth-of-type(1)::before" in css
    assert ".sg-product-panel__row span:nth-of-type(2)::before" in css


def test_homepage_keeps_the_branded_footer_visible() -> None:
    content = (DOCS / "index.md").read_text(encoding="utf-8")
    front_matter = content.split("---", 2)[1] if content.startswith("---") else ""
    assert "footer" not in front_matter
    footer = (ROOT / "overrides" / "partials" / "footer.html").read_text(encoding="utf-8")
    assert "sg-footer__grid" in footer
    assert "page.previous_page" in footer and "page.next_page" in footer
    assert "Priyanshu Singh" in footer
    assert "https://pypi.org/project/schemaguard-engine/" in footer


def test_every_authored_schemaguard_class_has_a_stylesheet_rule() -> None:
    used: set[str] = set()
    for markdown_path in MARKDOWN_FILES:
        content = _strip_fenced_code(markdown_path.read_text(encoding="utf-8"))
        for class_value in re.findall(r"\bclass\s*=\s*['\"]([^'\"]+)['\"]", content):
            used.update(class_value.split())

    css = "\n".join(path.read_text(encoding="utf-8") for path in CSS_FILES)
    missing = [
        token
        for token in sorted(used)
        if not re.search(r"\." + re.escape(token) + r"(?=[\s:{.#,>+~\[])", css)
    ]
    assert not missing, "Authored SchemaGuard components without CSS rules: " + ", ".join(missing)


def test_zensical_shell_and_native_drawer_are_not_overridden() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    # Native layout and checkbox-driven drawer/search are owned by Zensical.
    forbidden = (
        r"(?m)^\s*\.md-main__inner\s*\{",
        r"\.md-sidebar(?:--primary|--secondary)?\s*\{[^}]*position\s*:\s*fixed",
        r"html\s*,\s*body\s*\{[^}]*overflow-x\s*:\s*clip",
    )
    for pattern in forbidden:
        assert not re.search(pattern, css, flags=re.S), f"Native shell override found: {pattern}"
    assert "#__drawer" not in css and "#__search" not in css and ".md-overlay" not in css
    assert "@media screen and (max-width: 76.25em)" in css
    assert "backdrop-filter: none" in css
    assert "overflow-x: auto" in css


def test_header_uses_theme_scoped_chrome_tokens() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    assert "--sg-chrome-bg:" in css and "--sg-chrome-fg:" in css
    assert "background: var(--sg-chrome-bg)" in css
    assert "color: var(--sg-chrome-fg)" in css
    assert ".md-header .md-search__button" in css
    assert ".md-header .md-search__button::after" in css
    assert "background: rgba(243, 247, 251, 0.12)" in css
    assert ".md-header .md-search__button:focus-visible" in css


def test_pypi_readme_shows_project_logo_and_test_status() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert 'alt="SchemaGuard logo"' in readme
    assert "assets/images/schemaguard-mark.svg" in readme
    assert "actions/workflows/tests.yml/badge.svg" in readme


def test_design_tokens_cover_both_theme_schemes() -> None:
    css = (ROOT / "docs" / "assets" / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    assert '[data-md-color-scheme="default"]' in css
    assert '[data-md-color-scheme="slate"]' in css
    for token in ("--md-default-bg-color", "--md-default-fg-color", "--md-primary-fg-color",
                  "--md-accent-fg-color", "--md-code-bg-color", "--md-typeset-a-color"):
        assert token in css
    assert "prefers-reduced-motion: reduce" in css
    assert ":focus-visible" in css


def test_homepage_has_responsive_capability_and_workflow_sections() -> None:
    content = (DOCS / "index.md").read_text(encoding="utf-8")
    assert "Make Data Quality" in content
    assert "Observable, Testable, and Reliable." in content
    assert "Six core capabilities" in content
    pipeline = re.search(r'<div class="sg-pipeline".*?</div>\s*</div>', content, flags=re.S)
    assert pipeline is not None
    assert "style=" not in pipeline.group(0)
    assert "Pandas" in content and "Polars" in content
    assert "guides/contracts/" in content and "guides/drift/" in content


def test_theme_assets_and_footer_routes_exist() -> None:
    config = tomllib.loads((ROOT / "zensical.toml").read_text(encoding="utf-8"))
    logo = DOCS / config["project"]["theme"]["logo"]
    assert logo.is_file()
    assert (ROOT / "overrides" / "main.html").is_file()
    for route in ("getting-started/", "guides/profiling/", "guides/cleaning/",
                  "guides/contracts/", "guides/drift/", "api/", "limitations/", "contributing/"):
        target = DOCS / route
        assert target.with_suffix(".md").is_file() or (target / "index.md").is_file(), route


def test_docs_workflow_rebuilds_when_theme_overrides_change() -> None:
    workflow = (ROOT / ".github" / "workflows" / "docs.yml").read_text(encoding="utf-8")
    assert '"overrides/**"' in workflow
    assert "zensical build --clean" in workflow
