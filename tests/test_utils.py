from mkdocs_print_site_plugin.utils import get_print_page_alternates, prepend_once


def test_prepend_once():
    items = ["b.css", "a.css"]
    prepend_once(items, ["a.css", "c.css"])
    assert items == ["c.css", "b.css", "a.css"]


def test_get_print_page_alternates():
    alternates = [
        {"name": "English", "link": "/", "lang": "en"},
        {"name": "Français", "link": "/docs/fr/index.html", "lang": "fr"},
        {"name": "Elsewhere", "link": "https://example.com/de/", "lang": "de"},
    ]
    assert [a["link"] for a in get_print_page_alternates(alternates, "print_page/", {"en", "fr"})] == [
        "/print_page/",
        "/docs/fr/print_page/",
        "https://example.com/de/",
    ]
    # Does not modify the input
    assert alternates[0]["link"] == "/"
