import pytest

from mkdocs_print_site_plugin.urls import (
    add_code_block_ids,
    fix_href_links,
    fix_image_src,
    fix_tabbed_content,
    get_page_key,
    is_attachment,
    is_external,
    update_anchor_ids,
)


def test_get_page_key():
    """
    Test page key.
    """
    assert get_page_key("index.html") == "index"
    assert get_page_key("/") == "index"
    assert get_page_key(".") == "index"
    assert get_page_key("abc/") == "abc"
    assert get_page_key("abc.html") == "abc"
    assert get_page_key("/folder/subfolder/index.html") == "folder-subfolder-index"


def test_is_external():
    assert is_external("https://www.google.com")
    assert is_external("mailto:me@abc.com")
    assert not is_external("/index.html")
    assert not is_external("index.html")


def test_is_attachment():
    assert is_attachment("/file.py")
    assert is_attachment("../files/file.xlsx")
    assert not is_attachment("https://www.google.com")
    assert not is_attachment("../")
    assert not is_attachment("../page/subpage.html#md")


def test_fix_href_links():
    html = '<h1><a href="page.html#anchor-link">the link</a></h1>'
    result = '<h1><a href="#page-anchor-link">the link</a></h1>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<a href="test"'
    result = '<a href="#test"'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a href="a/">page a</a></li><li><a href="z/">page z</a></li>'
    result = '<li><a href="#a">page a</a></li><li><a href="#z">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="z/">page z</a></li>'
    result = '<li><a class = "bla" href="#z">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="#section">page z</a></li>'
    result = '<li><a class = "bla" href="#this_page-section">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="../z.html#anchor">page z</a></li>'
    result = '<li><a class = "bla" href="#z-anchor">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="z/#section">page z</a></li>'
    result = '<li><a class = "bla" href="#z-section">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="../../../z.html">page z</a></li>'
    result = '<li><a class = "bla" href="#z">page z</a></li>'
    assert fix_href_links(html, "this_page", "/") == result

    html = '<li><a class = "bla" href="../Section1/#reference">page z</a></li>'
    result = '<li><a class = "bla" href="#chapter1-section1-reference">page z</a></li>'
    assert fix_href_links(html, "this_page", "/Chapter1/Section2/") == result

    # Link to the homepage from a page in a top-level directory (MkDocs page URLs have no leading slash)
    html = '<a href="..">Home</a>'
    result = '<a href="#index">Home</a>'
    assert fix_href_links(html, "tags", "tags/") == result

    html = "<td>Wraps the hero teaser (if available)</td>\n</tr>\n<tr>\n<td><code>htmltitle</code></td>\n<td>Wraps the <code><title></code> tag</td>\n</tr>\n<tr>\n<td><code>libs</code></td>\n<td>Wraps"  # noqa
    result = fix_href_links(html, "this_page", "/")
    assert result == html


def test_update_anchor_ids_noupdate():
    # Make sure no changes are made
    htmls = [
        '<h1><a href="page.html#anchor-link">the link</a></h1>',
        '<a href="test"',
        '<li><a href="a/">page a</a></li><li><a href="z/">page z</a></li>',
        '<li><a class = "bla" href="z/">page z</a></li>',
        "<td>Wraps the hero teaser (if available)</td>\n</tr>\n<tr>\n<td><code>htmltitle</code></td>\n<td>Wraps the <code><title></code> tag</td>\n</tr>\n<tr>\n<td><code>libs</code></td>\n<td>Wraps",  # noqa
        '<h1>no "id" here</h1>',
    ]

    for html in htmls:
        assert update_anchor_ids(html, "this_page") == html


@pytest.mark.parametrize(
    "html_element", ["h1", "h2", "h6", "li", "sup", "a", "span", "input", "div"]
)
def test_update_anchor_ids(html_element):
    """
    Test changing ids.
    """
    html = f'<{html_element} id="a-section-on-something">A Section on something</{html_element}>'
    result = f'<{html_element} id="this_page-a-section-on-something">A Section on something</{html_element}>'
    assert update_anchor_ids(html, "this_page") == result

    # Make sure changes are made
    html = (
        f'<{html_element} class="something" id="a-section-on-something">A Section on something</{html_element}>'
    )
    result = f'<{html_element} class="something" id="this_page-a-section-on-something">A Section on something</{html_element}>'
    assert update_anchor_ids(html, "this_page") == result


def test_fix_image_src():
    """
    Test fixing image source.
    """
    # Make sure no changes are made

    html = '<h1><a href="page.html#anchor-link">the link</a></h1>'
    assert fix_image_src(html, "this_page", "print_page/") == html

    html = '<a href="test"'
    assert fix_image_src(html, "this_page", "print_page/") == html

    html = '<li><a href="a/">page a</a></li><li><a href="z/">page z</a></li>'
    assert fix_image_src(html, "this_page", "print_page/") == html

    html = '<li><a class = "bla" href="z/">page z</a></li>'
    assert fix_image_src(html, "this_page", "print_page/") == html

    html = "<td>Wraps the hero teaser (if available)</td>\n</tr>\n<tr>\n<td><code>htmltitle</code></td>\n<td>Wraps the <code><title></code> tag</td>\n</tr>\n<tr>\n<td><code>libs</code></td>\n<td>Wraps"  # noqa
    assert fix_image_src(html, "this_page", "print_page/") == html

    # Make sure absolute urls stay intact
    html = '<img src="/img.png">'
    assert fix_image_src(html, "this_page", "print_page.html") == html

    # Make sure base64 images stay intact
    html = '<img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAABHNCSVQICAgIfAhkiAAAAAlwSFlzAAAApgAAAKYB3X3/OAAAABl0RVh0U29mdHdhcmUAd3d3Lmlua3NjYXBlLm9yZ5vuPBoAAANCSURBVEiJtZZPbBtFFMZ/M7ubXdtdb1xSFyeilBapySVU8h8OoFaooFSqiihIVIpQBKci6KEg9Q6H9kovIHoCIVQJJCKE1ENFjnAgcaSGC6rEnxBwA04Tx43t2FnvDAfjkNibxgHxnWb2e/u992bee7tCa00YFsffekFY+nUzFtjW0LrvjRXrCDIAaPLlW0nHL0SsZtVoaF98mLrx3pdhOqLtYPHChahZcYYO7KvPFxvRl5XPp1sN3adWiD1ZAqD6XYK1b/dvE5IWryTt2udLFedwc1+9kLp+vbbpoDh+6TklxBeAi9TL0taeWpdmZzQDry0AcO+jQ12RyohqqoYoo8RDwJrU+qXkjWtfi8Xxt58BdQuwQs9qC/afLwCw8tnQbqYAPsgxE1S6F3EAIXux2oQFKm0ihMsOF71dHYx+f3NND68ghCu1YIoePPQN1pGRABkJ6Bus96CutRZMydTl+TvuiRW1m3n0eDl0vRPcEysqdXn+jsQPsrHMquGeXEaY4Yk4wxWcY5V/9scqOMOVUFthatyTy8QyqwZ+kDURKoMWxNKr2EeqVKcTNOajqKoBgOE28U4tdQl5p5bwCw7BWquaZSzAPlwjlithJtp3pTImSqQRrb2Z8PHGigD4RZuNX6JYj6wj7O4TFLbCO/Mn/m8R+h6rYSUb3ekokRY6f/YukArN979jcW+V/S8g0eT/N3VN3kTqWbQ428m9/8k0P/1aIhF36PccEl6EhOcAUCrXKZXXWS3XKd2vc/TRBG9O5ELC17MmWubD2nKhUKZa26Ba2+D3P+4/MNCFwg59oWVeYhkzgN/JDR8deKBoD7Y+ljEjGZ0sosXVTvbc6RHirr2reNy1OXd6pJsQ+gqjk8VWFYmHrwBzW/n+uMPFiRwHB2I7ih8ciHFxIkd/3Omk5tCDV1t+2nNu5sxxpDFNx+huNhVT3/zMDz8usXC3ddaHBj1GHj/As08fwTS7Kt1HBTmyN29vdwAw+/wbwLVOJ3uAD1wi/dUH7Qei66PfyuRj4Ik9is+hglfbkbfR3cnZm7chlUWLdwmprtCohX4HUtlOcQjLYCu+fzGJH2QRKvP3UNz8bWk1qMxjGTOMThZ3kvgLI5AzFfo379UAAAAASUVORK5CYII=">'
    assert fix_image_src(html, "this_page", "print_page.html") == html
    
    # Make sure changes are made
    html = '<img src="../appendix/table.png">'
    result = '<img src="../appendix/table.png">'
    assert fix_image_src(html, "this_page", "print_page.html") == result

    result = '<img src="../../appendix/table.png">'
    assert fix_image_src(html, "this_page", "print_page/") == result

    # Print page of a non-default language, see mkdocs-static-i18n
    html = '<img src="../../img.png">'
    assert fix_image_src(html, "fr/a/", "fr/print_page/") == '<img src="../../img.png">'
    assert fix_image_src('<img src="../img.png">', "fr/a.html", "fr/print_page.html") == '<img src="../img.png">'


def test_fix_image_src_of_video_audio_and_srcset():
    html = (
        '<video poster="p.png" src="v.mp4" controls><source src="v.webm" type="video/webm"></video>'
        '<audio src="a.mp3"></audio>'
        '<picture><source srcset="s.png 1x,s2.png 2x"><img src="i.png" srcset="i.png, i2.png 2x, data:image/png;base64,AA 3x"></picture>'
        '<a src="x.png">'
    )
    assert fix_image_src(html, "sub/page/", "print_page/") == (
        '<video poster="../sub/page/p.png" src="../sub/page/v.mp4" controls>'
        '<source src="../sub/page/v.webm" type="video/webm"></video>'
        '<audio src="../sub/page/a.mp3"></audio>'
        '<picture><source srcset="../sub/page/s.png 1x,../sub/page/s2.png 2x">'
        '<img src="../sub/page/i.png" srcset="../sub/page/i.png, ../sub/page/i2.png 2x, data:image/png;base64,AA 3x"></picture>'
        '<a src="x.png">'
    )


def test_fix_href_links_does_not_rewrite_already_fixed_links():
    # 'a/' becomes '#a', which must not then be treated as the in-page anchor '#a'
    html = '<a href="a/">x</a><a href="#a">y</a>'
    assert fix_href_links(html, "this_page", "/") == '<a href="#a">x</a><a href="#this_page-a">y</a>'


def test_fix_href_links_url_with_two_hashes():
    assert fix_href_links('<a href="a/#b#c">x</a>', "p", "/") == '<a href="#a-b#c">x</a>'


@pytest.mark.parametrize(
    "href, page_url, print_page_url, result",
    [
        ("../z/#x", "a/", "print_page/", "../z/#x"),
        ("../sub/z/", "a/", "print_page/", "../sub/z/"),
        ("../", "a/", "print_page/", ".."),
        ("z.html#x", "a.html", "print_page.html", "z.html#x"),
        ("../z/", "fr/a/", "fr/print_page/", "../z/"),
        ("/docs/z/#x", "a/", "print_page/", "/docs/z/#x"),
    ],
)
def test_fix_href_links_to_pages_not_on_the_print_page(href, page_url, print_page_url, result):
    html = f'<a href="{href}">x</a>'
    assert fix_href_links(html, "a", page_url, print_page_url, printed_keys={"a"}) == f'<a href="{result}">x</a>'


def test_fix_href_links_to_pages_on_the_print_page():
    html = '<a href="../b/#y">y</a>'
    assert fix_href_links(html, "a", "a/", "print_page/", printed_keys={"a", "b"}) == '<a href="#b-y">y</a>'


def test_update_anchor_ids_only_changes_the_id_attribute():
    assert update_anchor_ids('<h2 class="foo" id="foo">T</h2>', "k") == '<h2 class="foo" id="k-foo">T</h2>'


def test_update_anchor_ids_does_not_cross_tags():
    assert update_anchor_ids('<h2 class="a">T</h2><div id="d">', "k") == '<h2 class="a">T</h2><div id="k-d">'


def test_fix_tabbed_content():
    # The id of the <input> is prefixed by update_anchor_ids, like all ids
    html = '<input checked="checked" id="__tabbed_1_1" name="__tabbed_1" type="radio"><label for="__tabbed_1_1">C</label>'
    assert fix_tabbed_content(html, "k") == (
        '<input checked="checked" id="__tabbed_1_1" name="k-__tabbed_1" type="radio">'
        '<label for="k-__tabbed_1_1">C</label>'
    )
    # Attributes of other tags are left alone
    html = '<input type="checkbox"> <x name="y"><label>L</label><span for="z">'
    assert fix_tabbed_content(html, "k") == html


def test_is_external_relative_paths_starting_with_scheme_like_words():
    assert is_external("//cdn.example.com/a.js")
    assert is_external("www.example.com")
    assert is_external("ftp://example.com")
    assert not is_external("http-status-codes/")
    assert not is_external("www-setup/")



def test_fix_href_links_keeps_empty_anchor():
    assert fix_href_links('<a href="#">top</a>', "p", "/") == '<a href="#">top</a>'


def test_add_code_block_ids():
    html = '<div class="language-python highlight"><pre></pre></div><div class="highlight"><pre></pre></div>'
    assert add_code_block_ids(html, "p") == (
        '<div class="language-python highlight" id="p-__highlight_1"><pre></pre></div>'
        '<div class="highlight" id="p-__highlight_2"><pre></pre></div>'
    )
