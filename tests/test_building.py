"""
Test that builds with different setting succeed.

Note that pytest offers a `tmp_path`.

You can reproduce locally with:

```python
%load_ext autoreload
%autoreload 2
import os
import tempfile
import shutil
from pathlib import Path
tmp_path = Path(tempfile.gettempdir()) / 'pytest-table-builder'
if os.path.exists(tmp_path):
    shutil.rmtree(tmp_path)
os.mkdir(tmp_path)
```

"""

import logging
import os
import re
import shutil

from click.testing import CliRunner
from mkdocs.__main__ import build_command


def setup_clean_mkdocs_folder(mkdocs_yml_path, output_path):
    """
    Sets up a clean mkdocs directory.

    outputpath/testproject
    ├── docs/
    └── mkdocs.yml

    Args:
        mkdocs_yml_path (Path): Path of mkdocs.yml file to use
        output_path (Path): Path of folder in which to create mkdocs project

    Returns:
        testproject_path (Path): Path to test project
    """
    assert os.path.exists(mkdocs_yml_path)

    testproject_path = output_path / "testproject"

    # Create empty 'testproject' folder
    if os.path.exists(str(testproject_path)):
        logging.warning(
            """This command does not work on windows.
        Refactor your test to use setup_clean_mkdocs_folder() only once"""
        )
        shutil.rmtree(str(testproject_path))

    # Copy correct mkdocs.yml file and our test 'docs/'
    yml_dir = os.path.dirname(mkdocs_yml_path)
    shutil.copytree(yml_dir, str(testproject_path))
    shutil.copyfile(mkdocs_yml_path, str(testproject_path / "mkdocs.yml"))

    assert os.path.exists(str(testproject_path / "mkdocs.yml"))
    return testproject_path


def build_docs_setup(testproject_path):
    """
    Runs the `mkdocs build` command.

    Args:
        testproject_path (Path): Path to test project

    Returns:
        command: Object with results of command
    """
    cwd = os.getcwd()
    os.chdir(str(testproject_path))

    try:
        run = CliRunner().invoke(build_command, catch_exceptions=True)
        os.chdir(cwd)
        return run
    except:
        os.chdir(cwd)
        raise


def check_build(tmp_path, project_mkdocs, exit_code=0):
    """
    Test to make sure build fails or succeeds.
    """
    tmp_proj = setup_clean_mkdocs_folder(
        "tests/fixtures/projects/%s" % project_mkdocs, tmp_path
    )
    result = build_docs_setup(tmp_proj)

    msg = "cwd: %s, result: %s, exception: %s, exc_info: %s" % (
        os.getcwd(),
        result,
        result.exception,
        result.exc_info,
    )
    assert result.exit_code == exit_code, msg
    return tmp_proj


def text_in_page(tmp_proj, page_path, text):
    """
    Test if string exists in page.
    """
    page = tmp_proj / "site" / page_path
    assert page.exists(), "%s does not exist" % page_path
    contents = page.read_text(encoding="utf-8")
    return re.search(text, contents)


# Tests ####
def test_readthedocs(tmp_path):
    """
    Test.
    """
    check_build(tmp_path, "basic/mkdocs_readthedocs.yml")


def test_windmill(tmp_path):
    """
    Test.
    """
    check_build(tmp_path, "basic/mkdocs_windmill.yml")


def test_no_toc(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_no_toc.yml")

    # Table of contents should NOT be there
    assert not text_in_page(
        prj_path, "print_page/index.html", '<div id="print-page-toc"'
    )


def test_add_to_nav_works(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_addtonav_false.yml")

    # print page should not be in navigation
    assert not text_in_page(prj_path, "index.html", 'class="nav-link">Print Site</a>')


def test_basic_build(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs.yml")

    # Print page should be in the navigation
    assert text_in_page(prj_path, "index.html", 'class="nav-link">Print Site</a>')

    # Table of contents should be there
    assert text_in_page(prj_path, "print_page/index.html", '<div id="print-page-toc"')

    # Make sure all 3 pages are combined and present
    assert text_in_page(
        prj_path, "print_page/index.html", '<h1 id="index-homepage">Homepage'
    )
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="a-a">A<')
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="z-z">Z')


def test_basic_build2(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_no_directory_urls.yml")

    # Print page should be in the navigation
    assert text_in_page(prj_path, "index.html", 'class="nav-link">Print Site</a>')

    # Table of contents should be there
    assert text_in_page(prj_path, "print_page.html", '<div id="print-page-toc"')

    # Make sure all 3 pages are combined and present
    assert text_in_page(
        prj_path, "print_page.html", '<h1 id="index-homepage">Homepage</h1>'
    )
    assert text_in_page(prj_path, "print_page.html", '<h1 id="a-a">A</h1>')
    assert text_in_page(prj_path, "print_page.html", '<h1 id="z-z">Z</h1>')


def test_basic_build3(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_with_nav.yml")

    # Print page should be in the navigation
    assert text_in_page(prj_path, "index.html", 'class="nav-link">Print Site</a>')

    # Make sure all 3 pages are combined and present
    assert text_in_page(
        prj_path, "print_page/index.html", '<h1 id="index-homepage">Homepage</h1>'
    )
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="a-a">A</h1>')
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="z-z">Z</h1>')


def test_basic_build4(tmp_path):
    """
    Test.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_with_nav_and_theme.yml")

    # Print page should be in the navigation
    assert text_in_page(
        prj_path,
        "index.html",
        r'href="print_page\/" class="md-nav__link"',
    )

    # Make sure all 3 pages are combined and present
    assert text_in_page(
        prj_path, "print_page/index.html", '<h1 id="index-homepage">Homepage</h1>'
    )
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="a-a">A</h1>')
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="z-z">Z</h1>')


def test_basic_build5(tmp_path):
    """
    Test extensions.
    """
    prj_path = check_build(tmp_path, "with_markdown_ext/mkdocs.yml")

    # Print page should be in the navigation
    assert text_in_page(
        prj_path,
        "index.html",
        'href="print_page/" class="md-nav__link"',
    )

    # Sample some of the pages and make sure they are present in print page
    assert text_in_page(prj_path, "print_page/index.html", "PyMdown Extensions")
    assert text_in_page(prj_path, "print_page/index.html", "Footnotes")
    assert text_in_page(prj_path, "print_page/index.html", "Page two")


def test_basic_build6(tmp_path):
    """
    Checks if adding subsection to the navigation does not break plugin.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_weird_nav.yml")

    # Print page should be in the navigation
    assert text_in_page(
        prj_path,
        "index.html",
        'href="print_page/" class="md-nav__link"',
    )

    # Make sure the subsection pages are also in the page.
    assert text_in_page(prj_path, "print_page/index.html", "Subsec 1")
    assert text_in_page(prj_path, "print_page/index.html", "Subsec 2")


def test_basic_build7(tmp_path):
    """
    Test when page does not start with h1 heading.

    As of v2.5.0, this is allowed (the plugin will add a heading to the print page)
    """
    check_build(tmp_path, "bad_headings/mkdocs.yml", exit_code=0)

def test_build_with_material_tags(tmp_path):
    """
    Test support with tags.
    """
    prj_path = check_build(tmp_path, "mkdocs_material_tags/mkdocs.yml", exit_code=0)

    # The tags plugin fills in the tags index page after on_page_content
    # See https://github.com/timvink/mkdocs-print-site-plugin/issues/130
    print_page = (prj_path / "site" / "print_page" / "index.html").read_text()
    assert print_page.count('class="md-tag"') >= 3, "Tags index listing is missing from the print page"
    assert 'href="#."' not in print_page, "Tags index links to the homepage are broken"

def test_basic_disable_plugin(tmp_path):
    """
    Test disabling plugin.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_material_disabled.yml", exit_code=0)

    # make sure print page does not exist
    page = prj_path / "site" / "print_page/index.html"
    assert not page.exists(), "%s exists but should not" % page


def test_exclude_page(tmp_path):
    """
    Makes sure excluding a page works.
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_do_not_print.yml")

    # Entire page is excluded, code from 'subsection1.md' should not be present
    assert not text_in_page(prj_path, "print_page/index.html", "rrI1f2gYE8V4")

    # Element in page is ignore (basically 'display: none'), should be present with the right class.
    assert text_in_page(
        prj_path,
        "print_page/index.html",
        '<p class="print-site-plugin-ignore">This paragraph is ignored, this unique code should not be found: V5lI1bUdnUI9</p>',  # noqa
    )

    # Test that globs also work for entire directories
    # subfolder/another_page.md has a code 'd1231dct9dkqwn2' that should not be present because we excluded the subfolder/ directory
    assert not text_in_page(prj_path, "print_page/index.html", "d1231dct9dkqwn2")


def test_basic_build99(tmp_path):
    """
    Test md extension.
    """
    # This is a weird test, as the markdown extension toc permalink setting seems
    # to persist across subsequent test runs..
    prj_path = check_build(tmp_path, "basic/mkdocs_toc_permalink.yml")

    # Print page should be in the navigation
    assert text_in_page(prj_path, "index.html", 'class="nav-link">Print Site</a>')

    # Make sure all 3 pages are combined and present
    assert text_in_page(
        prj_path, "print_page/index.html", '<h1 id="index-homepage">Homepage'
    )
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="a-a">A')
    assert text_in_page(prj_path, "print_page/index.html", '<h1 id="z-z">Z')


def test_html_page_in_nav_is_reported(tmp_path):
    """
    HTML pages in the nav (e.g. generated by mkdocs-typedoc) cannot be combined.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/124
    """
    tmp_proj = setup_clean_mkdocs_folder("tests/fixtures/projects/basic/mkdocs_nav_html_page.yml", tmp_path)
    result = build_docs_setup(tmp_proj)
    assert result.exit_code == 0, result.output
    assert "'typedoc/index.html' is not a Markdown page" in result.output
    assert text_in_page(tmp_proj, "print_page/index.html", 'id="index-homepage"')
    assert not text_in_page(tmp_proj, "print_page/index.html", "Generated API docs")
    assert not text_in_page(tmp_proj, "print_page/index.html", "#typedoc")


def test_toc_integrate_without_nav_warns(tmp_path, caplog):
    """
    With toc.integrate, the print page TOC is empty unless the print page is in the nav.
    """
    # mkdocs' logger does not propagate to the root logger that caplog listens on
    mkdocs_logger = logging.getLogger("mkdocs")
    mkdocs_logger.addHandler(caplog.handler)
    try:
        check_build(tmp_path, "basic/mkdocs_material_toc_integrate.yml")
    finally:
        mkdocs_logger.removeHandler(caplog.handler)
    assert "toc.integrate" in caplog.text


def test_custom_theme_without_404_template(tmp_path):
    """
    A custom theme (theme.name: null) with only a main.html has no 404.html template.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/73
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_custom_theme.yml")
    assert text_in_page(prj_path, "print_page/index.html", 'id="index-homepage"')
    assert text_in_page(prj_path, "print_page/index.html", 'src="../js/print-site.js"')


def test_material_privacy_plugin(tmp_path):
    """
    The privacy plugin should also replace external assets on the print page.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/101
    """
    prj_path = check_build(tmp_path, "basic/mkdocs_material_privacy.yml")
    # Material loads Google Fonts by default, which the privacy plugin self-hosts
    assert text_in_page(prj_path, "index.html", "assets/external/fonts.googleapis.com")
    assert not text_in_page(prj_path, "print_page/index.html", "https://fonts.googleapis.com")
    assert text_in_page(prj_path, "print_page/index.html", r'href="\.\./assets/external/fonts\.googleapis\.com')


def test_i18n_print_page_per_language(tmp_path):
    """
    mkdocs-static-i18n builds every language, each should get its own print page.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/70
    """
    prj_path = check_build(tmp_path, "i18n/mkdocs.yml")

    assert text_in_page(prj_path, "print_page/index.html", "English page A")
    assert not text_in_page(prj_path, "print_page/index.html", "en français")
    assert text_in_page(prj_path, "fr/print_page/index.html", "Page A en français")
    assert not text_in_page(prj_path, "fr/print_page/index.html", "English page A")

    # The language selector links to the print page of each language
    for page in ["print_page/index.html", "fr/print_page/index.html"]:
        assert text_in_page(prj_path, page, 'href="/print_page/" hreflang="en"')
        assert text_in_page(prj_path, page, 'href="/fr/print_page/" hreflang="fr"')

    # Relative images resolve from each print page
    assert text_in_page(prj_path, "print_page/index.html", 'src="../img/logo.png"')
    assert text_in_page(prj_path, "fr/print_page/index.html", 'src="../../img/logo.png"')

    # Building each language runs on_config again, which should not add the assets twice
    page = (prj_path / "site" / "fr" / "print_page" / "index.html").read_text(encoding="utf-8")
    assert page.count("print-site.js") == 1
    assert page.count("print-site.css") == 1


def test_i18n_add_to_navigation(tmp_path):
    prj_path = check_build(tmp_path, "i18n/mkdocs_addtonav.yml")

    assert text_in_page(prj_path, "index.html", 'href="print_page/"')
    assert text_in_page(prj_path, "fr/index.html", 'href="print_page/"')
    assert text_in_page(prj_path, "fr/print_page/index.html", "Page A en français")
    # The print page title follows the 'nav_translations' of mkdocs-static-i18n
    assert text_in_page(prj_path, "fr/index.html", "Imprimer")
    assert not text_in_page(prj_path, "index.html", "Imprimer")


def test_i18n_no_directory_urls(tmp_path):
    prj_path = check_build(tmp_path, "i18n/mkdocs_no_directory_urls.yml")

    assert text_in_page(prj_path, "print_page.html", "English page A")
    assert text_in_page(prj_path, "fr/print_page.html", "Page A en français")
    assert text_in_page(prj_path, "fr/print_page.html", 'href="/print_page.html" hreflang="en"')


def test_i18n_folder_structure(tmp_path):
    prj_path = check_build(tmp_path, "i18n/folder/mkdocs.yml")

    assert text_in_page(prj_path, "print_page/index.html", "English page A")
    assert text_in_page(prj_path, "fr/print_page/index.html", "Page A en français")
    assert text_in_page(prj_path, "fr/print_page/index.html", 'src="../../img/logo.png"')


def test_i18n_folder_structure_add_to_navigation(tmp_path):
    """
    mkdocs-static-i18n replaces the navigation, the print page should be added after that.
    """
    prj_path = check_build(tmp_path, "i18n/folder/mkdocs_addtonav.yml")

    assert text_in_page(prj_path, "index.html", 'href="print_page/"')
    assert text_in_page(prj_path, "fr/index.html", 'href="print_page/"')
    # The language folders are not sections in the print page
    assert not text_in_page(prj_path, "print_page/index.html", "md-section")


def test_i18n_site_url_per_language(tmp_path):
    prj_path = check_build(tmp_path, "i18n/mkdocs_site_url.yml")

    assert text_in_page(
        prj_path, "print_page/index.html", '<link rel="canonical" href="https://example.com/docs/print_page/">'
    )
    assert text_in_page(
        prj_path, "fr/print_page/index.html", '<link rel="canonical" href="https://example.fr/docs/fr/print_page/">'
    )
