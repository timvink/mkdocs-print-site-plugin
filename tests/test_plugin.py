from mkdocs_print_site_plugin.plugin import add_print_site_js_calls, remove_lazy_loading


def test_remove_lazy_loading():
    html = '<img loading="lazy" src="a.png"> <img alt="b" loading="lazy" src="b.png"><iframe loading="lazy">'
    assert remove_lazy_loading(html) == '<img src="a.png"> <img alt="b" src="b.png"><iframe loading="lazy">'


def test_add_print_site_js_calls():
    html = add_print_site_js_calls("<head></head><body></body>", ["a", "b"])
    assert html == (
        "<head><script type=\"text/javascript\">document.addEventListener('DOMContentLoaded', "
        "function () {a();b();})</script></head><body></body>"
    )
