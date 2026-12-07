"""
Build the MkDocs projects in tests/fixtures/projects and check the print page.
"""

import html
import os
import re
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner
from mkdocs.__main__ import build_command

FIXTURES = Path("tests/fixtures/projects")


def build(tmp_path, mkdocs_yml, exit_code=0, plugin_options=None):
    """
    Copy the folder of a fixture mkdocs.yml to tmp_path, and run `mkdocs build` with it.

    `plugin_options` replaces the options of the print-site plugin, which must be the last line of plugins.
    """
    mkdocs_yml = FIXTURES / mkdocs_yml
    project = tmp_path / "testproject"
    shutil.copytree(mkdocs_yml.parent, project)
    config = mkdocs_yml.read_text(encoding="utf-8")
    if plugin_options is not None:
        options = "".join(f"\n        {key}: {value}" for key, value in plugin_options.items())
        config = re.sub(r"- print-site.*$", "- print-site:" + options, config, count=1, flags=re.MULTILINE)
    (project / "mkdocs.yml").write_text(config, encoding="utf-8")

    cwd = os.getcwd()
    os.chdir(project)
    try:
        result = CliRunner().invoke(build_command, catch_exceptions=True)
    finally:
        os.chdir(cwd)

    assert result.exit_code == exit_code, f"output: {result.output}, exception: {result.exception!r}"
    return project, result


def read(project, page_path):
    page = project / "site" / page_path
    assert page.exists(), f"{page_path} does not exist"
    return page.read_text(encoding="utf-8")


def broken_anchor_links(page_html):
    """
    Return the in-page links of the print page content that point to an id that does not exist.
    """
    ids = set(re.findall(r"\sid=[\"']([^\"']+)[\"']", page_html))
    content = page_html[page_html.find('id="print-site-page"') :]
    hrefs = {html.unescape(href) for href in re.findall(r"<a\b[^>]*\bhref=[\"']#([^\"']+)[\"']", content)}
    return sorted(hrefs - ids)


@pytest.mark.parametrize(
    "mkdocs_yml, print_page",
    [
        ("basic/mkdocs.yml", "print_page/index.html"),
        ("basic/mkdocs_no_directory_urls.yml", "print_page.html"),
        ("basic/mkdocs_with_nav.yml", "print_page/index.html"),
        ("basic/mkdocs_with_nav_and_theme.yml", "print_page/index.html"),
        ("basic/mkdocs_toc_permalink.yml", "print_page/index.html"),
        ("basic/mkdocs_readthedocs.yml", "print_page/index.html"),
        ("basic/mkdocs_windmill.yml", "print_page/index.html"),
        ("basic/mkdocs_custom_theme.yml", "print_page/index.html"),
    ],
)
def test_all_pages_are_combined(tmp_path, mkdocs_yml, print_page):
    project, _ = build(tmp_path, mkdocs_yml)
    page = read(project, print_page)

    assert re.search(r'<h1 id="index-homepage">Homepage', page)
    assert re.search(r'<h1 id="a-a">A', page)
    assert re.search(r'<h1 id="z-z">Z', page)
    assert '<div id="print-page-toc"' in page
    assert broken_anchor_links(page) == []


def test_print_page_in_navigation(tmp_path):
    project, _ = build(tmp_path, "basic/mkdocs.yml")
    assert 'class="nav-link">Print Site</a>' in read(project, "index.html")

    project, _ = build(tmp_path / "addtonav_false", "basic/mkdocs_addtonav_false.yml")
    assert 'class="nav-link">Print Site</a>' not in read(project, "index.html")


def test_no_toc(tmp_path):
    project, _ = build(tmp_path, "basic/mkdocs_no_toc.yml")
    page = read(project, "print_page/index.html")
    assert '<div id="print-page-toc"' not in page


def test_disabled(tmp_path):
    project, _ = build(tmp_path, "basic/mkdocs_material_disabled.yml")
    assert not (project / "site" / "print_page" / "index.html").exists()


@pytest.mark.parametrize(
    "mkdocs_yml, page, print_page, index_href, page_href",
    [
        ("mkdocs.yml", "section/page/index.html", "print_page/index.html", "print_page/", "../../print_page/"),
        (
            "mkdocs_no_directory_urls.yml",
            "section/page.html",
            "print_page.html",
            "print_page.html",
            "../print_page.html",
        ),
    ],
)
def test_link_to_print_page(tmp_path, mkdocs_yml, page, print_page, index_href, page_href):
    """
    A Markdown link to 'print_page.md' resolves without a warning, which would fail the 'strict: true' build.
    """
    project, _ = build(tmp_path, f"print_page_link/{mkdocs_yml}")
    index = read(project, "index.html")
    assert f'href="{index_href}"' in index
    assert f'href="{page_href}"' in read(project, page)

    # Not in the navigation, sitemap or search index
    assert "Print Site" not in index
    assert "print_page" not in read(project, "sitemap.xml")
    assert "print_page" not in read(project, "search/search_index.json")

    # Within the print page, the links go to the start of its content
    content = read(project, print_page)
    assert content.count('href="#print-site-page"') == 2
    assert broken_anchor_links(content) == []


def test_numbering_skips_left_out_pages(tmp_path):
    """
    empty.md is left out of the print page, and should not leave a gap in the numbering.
    """
    project, result = build(tmp_path, "basic/mkdocs_weird_nav.yml")
    page = read(project, "print_page/index.html")
    assert "empty.md is empty and will be ignored" in result.output
    assert 'id="section-4" heading-number="4"' in page.replace("'", '"')
    assert 'heading-number="4.2"' in page
    assert "#empty" not in page


def test_page_without_leading_h1(tmp_path):
    project, result = build(tmp_path, "bad_headings/mkdocs.yml")
    assert "file is missing a leading h1 tag" in result.output
    assert broken_anchor_links(read(project, "print_page/index.html")) == []


def test_exclude(tmp_path):
    project, _ = build(tmp_path, "basic/mkdocs_do_not_print.yml")
    page = read(project, "print_page/index.html")

    # Excluded by file name, glob and directory
    assert "rrI1f2gYE8V4" not in page
    assert "d1231dct9dkqwn2" not in page
    assert 'id="z"' not in page
    # Links to excluded pages go to the page itself
    assert broken_anchor_links(page) == []
    assert '<a href="../z/">page z</a>' in page

    # Elements with this class are hidden with CSS
    assert (
        '<p class="print-site-plugin-ignore">This paragraph is ignored, this unique code should not be found: V5lI1bUdnUI9</p>'
        in page
    )


def test_html_page_in_nav_is_reported(tmp_path):
    """
    HTML pages in the nav (e.g. generated by mkdocs-typedoc) cannot be combined.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/124
    """
    project, result = build(tmp_path, "basic/mkdocs_nav_html_page.yml")
    page = read(project, "print_page/index.html")
    assert "'typedoc/index.html' is not a Markdown page" in result.output
    assert 'id="index-homepage"' in page
    assert "Generated API docs" not in page
    assert "#typedoc" not in page


def test_nested_sections(tmp_path):
    project, _ = build(tmp_path, "nested_sections/mkdocs.yml")
    page = read(project, "print_page/index.html").replace("'", '"')
    assert 'id="section-2-3-2" heading-number="2.3.2"' in page
    assert 'id="page3" heading-number="2.3.2.1"' in page
    assert broken_anchor_links(page) == []


def test_section_index_pages(tmp_path):
    """
    With mkdocs-section-index a section can be a page, printed with its content before the section's pages.
    """
    project, _ = build(tmp_path, "section_index/mkdocs.yml")
    page = read(project, "print_page/index.html").replace("'", '"')
    assert 'id="install" heading-number="1"' in page
    assert 'id="usage" heading-number="2"' in page
    assert 'id="usage-basics" heading-number="2.1"' in page
    assert page.index("Usage text.") < page.index("Basics text")
    assert "Install text." in page
    assert 'href="#install"' in page
    assert broken_anchor_links(page) == []

    project, _ = build(tmp_path / "excluded", "section_index/mkdocs.yml", plugin_options={"exclude": "['usage/index.md']"})
    page = read(project, "print_page/index.html").replace("'", '"')
    assert 'id="section-2" heading-number="2"' in page
    assert 'id="usage-basics" heading-number="2.1"' in page
    assert "Usage text." not in page


@pytest.mark.parametrize(
    "mkdocs_yml, print_page, img_prefix",
    [
        ("relative_images/mkdocs.yml", "print_page/index.html", "../"),
        ("relative_images/mkdocs_no_dir_urls.yml", "print_page.html", ""),
    ],
)
def test_relative_images(tmp_path, mkdocs_yml, print_page, img_prefix):
    project, _ = build(tmp_path, mkdocs_yml)
    page = read(project, print_page)
    for img in ["img/Picture0.png", "Chapter1/img/Picture1-1.png", "Chapter2/img/Picture2-2.png"]:
        assert f'src="{img_prefix}{img}"' in page
        assert (project / "site" / img).exists()


def test_markdown_extensions(tmp_path):
    project, _ = build(tmp_path, "with_markdown_ext/mkdocs.yml")
    page = read(project, "print_page/index.html")
    assert "PyMdown Extensions" in page
    # Tabbed content and footnotes get unique ids
    assert 'id="extensions-codehilite-__tabbed_1_1"' in page
    assert 'id="extensions-footnotes-fnref:1"' in page
    assert broken_anchor_links(page) == []


def test_custom_cover_page(tmp_path):
    project, _ = build(tmp_path, "with_markdown_ext/mkdocs_diff_cover_page.yml")
    page = read(project, "print_page/index.html")
    assert '<section id="print-site-cover-page">' in page
    assert "This cover page was altered!" in page
    assert "added content via extra: in mkdocs" in page


@pytest.mark.parametrize(
    "plugin_options, error",
    [
        ({"toc_depth": 7}, "'toc_depth' should be between 1 and 6"),
        ({"enumerate_headings_depth": 0}, "'enumerate_headings_depth' should be between 1 and 6"),
        ({"add_cover_page": "true", "cover_page_template": "missing.tpl"}, "'cover_page_template' not found"),
        ({"add_print_site_banner": "true", "print_site_banner_template": "missing.tpl"}, "not found"),
    ],
)
def test_invalid_config(tmp_path, plugin_options, error):
    _, result = build(tmp_path, "basic/mkdocs.yml", exit_code=1, plugin_options=plugin_options)
    assert error in result.output


def test_material_tags(tmp_path):
    """
    The tags plugin fills in the tags index page after on_page_content.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/130
    """
    project, _ = build(tmp_path, "mkdocs_material_tags/mkdocs.yml")
    page = read(project, "print_page/index.html")
    assert page.count('class="md-tag"') >= 3, "Tags index listing is missing from the print page"
    assert broken_anchor_links(page) == []


def test_autorefs(tmp_path):
    """
    mkdocs-autorefs resolves cross-references in on_env, before the page HTML is saved for the print page.
    """
    project, _ = build(tmp_path, "autorefs/mkdocs.yml")
    page = read(project, "print_page/index.html")
    assert 'href="#api-setup-steps"' in page
    assert "<autoref" not in page
    assert broken_anchor_links(page) == []


def print_toc(page_html):
    """
    Return the (href, title) pairs of the table of contents at the start of the print page.
    """
    toc = re.search(r'<div id="print-page-toc">(.*?)</div>', page_html, flags=re.DOTALL)
    assert toc, "no table of contents"
    return re.findall(r'<a href="#([^"]+)">([^<]+)</a>', toc.group(1))


@pytest.mark.parametrize(
    "mkdocs_yml",
    [
        "basic/mkdocs_readthedocs.yml",
        # The theme renders the page TOC in the left navigation, which is not there for the print page
        "basic/mkdocs_material_toc_integrate.yml",
    ],
)
def test_toc_does_not_depend_on_theme(tmp_path, mkdocs_yml):
    """
    The table of contents is part of the HTML of the print page, for every theme and without JavaScript.
    """
    project, _ = build(tmp_path, mkdocs_yml)
    page = read(project, "print_page/index.html")
    assert len(print_toc(page)) >= 3
    assert broken_anchor_links(page) == []
    assert "print-site.js" not in page


def test_custom_theme_without_404_template(tmp_path):
    """
    A custom theme (theme.name: null) with only a main.html has no 404.html template.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/73
    """
    project, _ = build(tmp_path, "basic/mkdocs_custom_theme.yml")
    assert '<div id="print-site-page"' in read(project, "print_page/index.html")


def test_404_page_keeps_its_own_asset_urls(tmp_path):
    """
    The print page should not change the template context of the 404 page.
    """
    project, _ = build(tmp_path, "basic/mkdocs_windmill.yml")
    assert 'href="/css/print-site.css"' in read(project, "404.html")


def test_print_page_uses_relative_base_url(tmp_path):
    """
    Like other pages, so the print page works when opened from disk or hosted in a subfolder.
    """
    project, _ = build(tmp_path, "basic/mkdocs_material_privacy.yml")
    page = read(project, "print_page/index.html")
    assert '"base": ".."' in page


def test_material_privacy_plugin(tmp_path):
    """
    The privacy plugin should also replace external assets on the print page.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/101
    """
    project, _ = build(tmp_path, "basic/mkdocs_material_privacy.yml")
    # Material loads Google Fonts by default, which the privacy plugin self-hosts
    assert "assets/external/fonts.googleapis.com" in read(project, "index.html")
    page = read(project, "print_page/index.html")
    assert "https://fonts.googleapis.com" not in page
    assert 'href="../assets/external/fonts.googleapis.com' in page


def test_i18n_print_page_per_language(tmp_path):
    """
    mkdocs-static-i18n builds every language, each should get its own print page.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/70
    """
    project, _ = build(tmp_path, "i18n/mkdocs.yml")
    en = read(project, "print_page/index.html")
    fr = read(project, "fr/print_page/index.html")

    assert "English page A" in en
    assert "en français" not in en
    assert "Page A en français" in fr
    assert "English page A" not in fr
    assert print_toc(fr) != print_toc(en)

    # A link to 'print_page.md' goes to the print page of the same language
    assert 'href="../print_page/"' in read(project, "a/index.html")
    assert 'href="../print_page/"' in read(project, "fr/a/index.html")

    # The language selector links to the print page of each language
    for page in [en, fr]:
        assert 'href="/print_page/" hreflang="en"' in page
        assert 'href="/fr/print_page/" hreflang="fr"' in page

    # Relative images resolve from each print page
    assert 'src="../img/logo.png"' in en
    assert 'src="../../img/logo.png"' in fr

    # Building each language runs on_config again, which should not add the assets twice
    assert fr.count("print-site.css") == 1


def test_i18n_add_to_navigation(tmp_path):
    project, _ = build(tmp_path, "i18n/mkdocs_addtonav.yml")

    assert 'href="print_page/"' in read(project, "index.html")
    assert 'href="print_page/"' in read(project, "fr/index.html")
    assert "Page A en français" in read(project, "fr/print_page/index.html")
    # The print page title follows the 'nav_translations' of mkdocs-static-i18n
    assert "Imprimer" in read(project, "fr/index.html")
    assert "Imprimer" not in read(project, "index.html")


def test_i18n_no_directory_urls(tmp_path):
    project, _ = build(tmp_path, "i18n/mkdocs_no_directory_urls.yml")

    assert "English page A" in read(project, "print_page.html")
    fr = read(project, "fr/print_page.html")
    assert "Page A en français" in fr
    assert 'href="/print_page.html" hreflang="en"' in fr
    assert 'href="print_page.html"' in read(project, "fr/a.html")


def test_i18n_folder_structure(tmp_path):
    project, _ = build(tmp_path, "i18n/folder/mkdocs.yml")

    assert "English page A" in read(project, "print_page/index.html")
    fr = read(project, "fr/print_page/index.html")
    assert "Page A en français" in fr
    assert 'src="../../img/logo.png"' in fr
    assert 'href="../print_page/"' in read(project, "a/index.html")
    assert 'href="../print_page/"' in read(project, "fr/a/index.html")


def test_i18n_folder_structure_add_to_navigation(tmp_path):
    """
    mkdocs-static-i18n replaces the navigation, the print page should be added after that.
    """
    project, _ = build(tmp_path, "i18n/folder/mkdocs_addtonav.yml")

    assert 'href="print_page/"' in read(project, "index.html")
    assert 'href="print_page/"' in read(project, "fr/index.html")
    # The language folders are not sections in the print page
    assert "md-section" not in read(project, "print_page/index.html")


def test_i18n_site_url_per_language(tmp_path):
    project, _ = build(tmp_path, "i18n/mkdocs_site_url.yml")

    assert '<link rel="canonical" href="https://example.com/docs/print_page/">' in read(project, "print_page/index.html")
    assert '<link rel="canonical" href="https://example.fr/docs/fr/print_page/">' in read(
        project, "fr/print_page/index.html"
    )


def test_material_blog(tmp_path):
    """
    Blog posts are not in the navigation, and the blog page lists them with a template.

    The print page shows the posts after the blog page, like the blog: newest first.
    The archive and category views only list posts, and are left out.
    """
    project, result = build(tmp_path, "material_blog/mkdocs.yml")
    page = read(project, "print_page/index.html")
    assert "last* plugin" not in result.output
    assert "Rest of the first post" in page
    assert page.index("My second post") < page.index("My first post")
    assert 'heading-number="2.1"' in page
    assert "Archive" not in page.split('id="print-site-page"')[1]
    assert broken_anchor_links(page) == []


@pytest.mark.parametrize(
    "mkdocs_yml, warns",
    [
        ("basic/mkdocs_print_site_not_last.yml", True),
        # mkdocs-material's group plugin adds the plugins it enables after all other plugins
        ("basic/mkdocs_material_group.yml", False),
        ("basic/mkdocs_material_group_print_site.yml", False),
    ],
)
def test_plugin_order_warning(tmp_path, mkdocs_yml, warns):
    project, result = build(tmp_path, mkdocs_yml)
    assert ("last* plugin" in result.output) == warns
    assert 'id="index-homepage"' in read(project, "print_page/index.html")


def test_material_reference(tmp_path):
    """
    The features of the mkdocs-material reference end up on the print page, with unique ids per page.

    See https://squidfunk.github.io/mkdocs-material/reference/
    """
    project, _ = build(tmp_path, "material_reference/mkdocs.yml")
    page = read(project, "print_page/index.html")
    features = [
        # Admonitions, collapsible blocks
        'class="admonition note"',
        '<details class="warning">',
        '<details class="tip" open="open">',
        # Buttons, with a link to another page
        'class="md-button md-button--primary"',
        '<a class="md-button" href="#content"',
        # Formatting
        '<del class="critic">',
        '<ins class="critic">',
        '<mark class="critic">',
        "<ins>inserted</ins>",
        "<mark>marked text</mark>",
        "<del>strikethrough</del>",
        'class="keys"',
        # Icons and emojis, lists, tooltips
        'class="twemoji"',
        'class="task-list-item"',
        "<dl>",
        '<abbr title="Hyper Text Markup Language">HTML</abbr>',
        # Data tables, diagrams, grids, math
        "<table>",
        'class="mermaid"',
        'class="grid cards"',
        'class="arithmatex"',
        # Images, relative to the print page
        'src="../images/light.png#only-light"',
        'src="../images/dark.png#only-dark"',
        "<figcaption>",
        # Code blocks
        'class="filename"',
        'class="linenos"',
        'class="hll"',
        "# (1)!",
    ]
    missing = [feature for feature in features if feature not in page]
    assert missing == []
    # Content tabs, annotations and footnotes on several pages get unique ids
    for page_key in ["index", "content", "code"]:
        assert f'name="{page_key}-__tabbed_1"' in page
        assert f'id="{page_key}-fn:1"' in page
    assert page.count('class="annotate"') == 2
    # Code line anchors ('anchor_linenums') and the code blocks themselves, for the copy button
    assert 'id="code-__codelineno-0-1"' in page
    assert 'id="code-__highlight_1"' in page
    assert broken_anchor_links(page) == []
    ids = re.findall(r"\sid=\"([^\"]+)\"", page)
    assert [i for i in set(ids) if ids.count(i) > 1] == []


def test_default_cover_page_and_banner(tmp_path):
    project, _ = build(
        tmp_path,
        "basic/mkdocs.yml",
        plugin_options={"add_cover_page": "true", "add_print_site_banner": "true", "add_full_urls": "true"},
    )
    page = read(project, "print_page/index.html")
    assert '<section id="print-site-cover-page">' in page
    assert '<div id="print-site-banner">' in page
    assert 'class="print-site-add-full-url' in page


def test_dirty_build_warns(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr("sys.argv", ["mkdocs", "build", "--dirty"])
    build(tmp_path, "basic/mkdocs.yml")
    assert "only includes the pages that changed" in caplog.text
