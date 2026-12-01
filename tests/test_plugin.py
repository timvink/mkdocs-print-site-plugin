from mkdocs_print_site_plugin.plugin import remove_lazy_loading


def test_remove_lazy_loading():
    html = '<img loading="lazy" src="a.png"> <img alt="b" loading="lazy" src="b.png"><iframe loading="lazy">'
    assert remove_lazy_loading(html) == '<img src="a.png"> <img alt="b" src="b.png"><iframe loading="lazy">'
