from types import SimpleNamespace

from mkdocs_print_site_plugin.plugin import PrintSitePlugin, remove_lazy_loading


def test_remove_lazy_loading():
    html = '<img loading="lazy" src="a.png"> <img alt="b" loading="lazy" src="b.png"><iframe loading="lazy">'
    assert remove_lazy_loading(html) == '<img src="a.png"> <img alt="b" src="b.png"><iframe loading="lazy">'


def test_link_to_pdf():
    plugin = PrintSitePlugin()
    plugin.config = {"enabled": True, "path_to_pdf": "assets/site.pdf"}
    page = SimpleNamespace(file=SimpleNamespace(url="a/b/"))
    plugin.on_page_content("", page=page, config={}, files=[])
    assert page.url_to_pdf == "../../assets/site.pdf"

    plugin.config["path_to_pdf"] = "https://example.com/site.pdf"
    plugin.on_page_content("", page=page, config={}, files=[])
    assert page.url_to_pdf == "https://example.com/site.pdf"


def test_plugin_compatibility():
    """
    The print page is not a regular page, so the plugin runs the on_post_page parts of other plugins itself.
    """
    plugin = PrintSitePlugin()
    plugin.print_page = "print page"
    plugins = {
        "charts": SimpleNamespace(add_javascript_variables=lambda html, page, config: html + "<charts>"),
        "drawio": SimpleNamespace(render_drawio_diagrams=lambda html, page: html + "<drawio>"),
        "material/privacy": SimpleNamespace(on_post_page=lambda html, page, config: html + "<privacy>"),
    }
    assert plugin._apply_plugin_compatibility("", {"plugins": plugins}) == "<charts><drawio><privacy>"
