import re
from types import SimpleNamespace

import pytest

from mkdocs_print_site_plugin.renderer import Renderer


def page(name, html=None, title=None, markdown=True, tags=None):
    src_path = f"{name}.md" if markdown else f"{name}.html"
    item = SimpleNamespace(
        is_page=True,
        is_section=False,
        title=title or name.upper(),
        url=f"{name}/",
        meta={"tags": tags} if tags else {},
        file=SimpleNamespace(src_path=src_path, is_documentation_page=lambda: markdown),
    )
    if html is not None:
        item.html = html
    return item


def section(title, children):
    return SimpleNamespace(is_page=False, is_section=True, title=title, children=children)


def section_page(name, html, children):
    item = page(name, html)
    item.is_section = True
    item.children = children
    return item


def link(title):
    return SimpleNamespace(is_page=False, is_section=False, title=title)


def render(items, **options):
    plugin_config = {
        "enumerate_headings": True,
        "enumerate_headings_depth": 6,
        "toc_depth": 6,
        "exclude": [],
        "add_table_of_contents": True,
        **options,
    }
    print_page = SimpleNamespace(url="print_page/", is_page=True, is_section=False)
    return Renderer(plugin_config, print_page=print_page).write_combined(items + [print_page])


def toc_titles(toc):
    def walk(links):
        for anchor_link in links:
            yield anchor_link.title
            yield from walk(anchor_link.children)

    return list(walk(toc.items))


def test_numbering_skips_pages_that_are_left_out():
    items = [
        page("a", "<h1 id='a'>A</h1>"),
        page("excluded", "<h1>Excluded</h1>"),
        page("typedoc", "<p>generated</p>", markdown=False),
        page("empty", ""),
        page("not_rendered"),
        link("External"),
        section("Only excluded pages", [page("excluded2", "<h1>X</h1>")]),
        section("S", [page("b", "<h1 id='b'>B</h1>")]),
    ]
    html, toc = render(items, exclude=["excluded*"])

    assert toc_titles(toc) == ["1 A", "2 S", "2.1 B"]
    assert 'id="b" heading-number="2.1"' in html
    for left_out in ("Excluded", "generated", "Only excluded pages", "External"):
        assert left_out not in html


def test_adds_missing_h1():
    html, _ = render([page("a", '<h2 id="x">Sub</h2>'), page("b", "<p>No headings</p>")])
    assert '<h1 id="a-a">A</h1><h2 id="a-x">Sub</h2>' in html
    assert '<h1 id="b-b">B</h1><p>No headings</p>' in html


def test_toc_depth():
    items = [section("S", [section("T", [page("a", "<h1>A</h1>")])])]
    assert toc_titles(render(items, toc_depth=2)[1]) == ["1 S", "1.1 T"]
    assert toc_titles(render(items, toc_depth=3)[1]) == ["1 S", "1.1 T", "1.1.1 A"]
    # toc_depth only applies to the table of contents of the print page
    assert len(toc_titles(render(items, toc_depth=1, add_table_of_contents=False)[1])) == 3


def test_toc_html():
    items = [page("a", "<h1>A</h1>", title="A &amp; B"), section("S", [section("T", [page("b", "<h1>B</h1>")])])]
    html, _ = render(items, toc_depth=2, toc_title="Contents")
    assert (
        '<h1 class="print-page-toc-title">Contents</h1>'
        '<ul><li><a href="#a">1 A &amp; B</a></li>'
        '<li><a href="#section-2">2 S</a><ul><li><a href="#section-2-1">2.1 T</a></li></ul></li></ul>'
    ) in html
    # The table of contents comes before the pages
    assert html.index('id="print-page-toc"') < html.index("<h1>A</h1>")

    assert 'id="print-page-toc"' not in render(items, add_table_of_contents=False)[0]


def test_enumerate_headings_disabled():
    html, toc = render([page("a", "<h1>A</h1>")], enumerate_headings=False)
    assert toc_titles(toc) == ["A"]
    assert "print-site-enumerate-headings" not in html.split("<style>")[0]


@pytest.mark.parametrize(
    "depth, numbered_headings",
    [
        (1, []),
        (2, ["h2"]),
        (3, ["h2", "h3"]),
    ],
)
def test_enumerate_headings_depth(depth, numbered_headings):
    html, toc = render([page("a", "<h1>A</h1>"), section("S", [page("b", "<h1>B</h1>")])], enumerate_headings_depth=depth)
    styles = html.split("<style>")[1]
    assert re.findall(r'\[id="a"\] (h\d):before', styles) == numbered_headings
    # Page b is one level deeper
    assert re.findall(r'\[id="b"\] (h\d):before', styles) == numbered_headings[:-1]
    if depth == 1:
        assert toc_titles(toc) == ["1 A", "2 S", "B"]


def test_inner_heading_styles():
    renderer = Renderer({"enumerate_headings_depth": 3})
    assert renderer._inner_heading_styles("p", "2.1", level=1) == (
        """.print-site-enumerate-headings [id="p"] h2:before { content: '2.1.' counter(counter-2-1-h2) ' ' }\n"""
        """.print-site-enumerate-headings [id="p"] h2 { counter-increment: counter-2-1-h2 }"""
    )
    styles = renderer._inner_heading_styles("p", "1", level=0)
    assert """[id="p"] h2 { counter-reset: counter-1-h3; counter-increment: counter-1-h2 }""" in styles
    assert """[id="p"] h3:before { content: '1.' counter(counter-1-h2) '.' counter(counter-1-h3) ' ' }""" in styles


def test_heading_styles_for_page_keys_that_are_not_css_identifiers():
    """
    Browsers drop rules with an invalid selector, like '#01-intro' for page '01-intro.md'.
    """
    html, _ = render([page("01-intro", "<h1>Intro</h1><h2>Sub</h2>"), page('v1.0"', "<h1>V1</h1>")])
    styles = html.split("<style>")[1]
    assert """[id="01-intro"] > h1:before { content: '1 ' }""" in styles
    assert """[id="01-intro"] h2 { counter-reset: counter-1-h3""" in styles
    assert r"""[id="v1.0\""] > h1:before""" in styles
    assert "#" not in styles


def test_tags():
    html, _ = render([page("a", "<h1>A</h1>", tags=["one", "two"])])
    assert "<nav class='md-tags'><span class='md-tag'>one</span><span class='md-tag'>two</span></nav><h1" in html


def test_headings_nest_under_sections():
    html, _ = render([page("a", "<h1>A</h1>"), section("S", [page("b", '<h1>B</h1><h2 id="x">X</h2>')])])
    assert "<h1>A</h1>" in html
    assert "<h1 aria-level=\"2\">B</h1><h2 aria-level=\"3\" id=\"b-x\">X</h2>" in html
    # Section titles are not nested at the top level
    assert "id='section-2' heading-number='2'><h1>S" in html


def test_section_that_is_a_page():
    """
    Like a section index page of mkdocs-section-index
    """
    items = [
        section_page("install", "<h1>Install</h1>", []),
        section_page("usage", "<h1>Usage</h1>", [page("basics", "<h1>Basics</h1>")]),
    ]
    html, toc = render(items)
    assert toc_titles(toc) == ["1 INSTALL", "2 USAGE", "2.1 BASICS"]
    assert 'id="usage" heading-number="2"' in html
    assert html.index("<h1>Usage</h1>") < html.index("Basics</h1>")
    assert "md-section" not in html

    # The section is printed as a section if its page is left out
    html, toc = render(items, exclude=["usage.md", "install.md"])
    assert toc_titles(toc) == ["1 USAGE", "1.1 BASICS"]
    assert "id='section-1' heading-number='1'><h1>USAGE" in html
    assert "<h1>Usage</h1>" not in html


def test_page_children_are_left_out_with_their_page():
    blog = section_page("blog", "<h1>Blog</h1>", [page("about", "<h1>About</h1>")])
    plugin_config = {"exclude": ["blog.md"], "toc_depth": 6}
    print_page = SimpleNamespace(url="print_page/", is_page=True, is_section=False)
    renderer = Renderer(plugin_config, print_page=print_page)
    html, _ = renderer.write_combined([blog, print_page], page_children={id(blog): [page("post", "<h1>Post</h1>")]})
    assert "About" in html
    assert "Post" not in html
