"""
Rewrite the URLs and ids in the HTML of a page, so it works when combined into the print page.

Within the HTML of a page with page key 'pagename':
    id="anchor"       --> id="pagename-anchor"
    href="#anchor"    --> href="#pagename-anchor"
    href="a/"         --> href="#a"
    href="a/#anchor"  --> href="#a-anchor", or relative to the print page if page 'a' is not on it
    src="img.png"     --> src relative to the print page, also for srcset and of video and audio

MkDocs page URLs have no leading slash, for example 'a/' or 'a.html' (see 'use_directory_urls').
"""

import html
import itertools
import posixpath
import re
from os.path import splitext
from urllib.parse import urlparse

from mkdocs.utils import get_relative_url

# A URL scheme (like 'https:', 'mailto:' or 'data:'), a protocol-relative URL, or a bare domain
EXTERNAL_URL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|www\.)", flags=re.IGNORECASE)

# Example in https://regex101.com/r/rMAHrE/520
HREF_LINK = re.compile(r"<a\s+([^>]*?\s+)?href=\"(.*?)\"", flags=re.IGNORECASE)
ELEMENT_ID = re.compile(r"(<[a-z][a-z0-9-]*\b[^>]*?\sid=\")([^\"]*)(\")", flags=re.IGNORECASE)
INPUT_NAME = re.compile(r"(<input\b[^>]*?\sname=\")([^\"]*)(\")", flags=re.IGNORECASE)
CODE_BLOCK_WITHOUT_ID = re.compile(r"<div class=\"([^\"]*\bhighlight\b[^\"]*)\">", flags=re.IGNORECASE)
LABEL_FOR = re.compile(r"(<label\b[^>]*?\sfor=\")([^\"]*)(\")", flags=re.IGNORECASE)
MEDIA_TAG = re.compile(r"<(?:img|video|audio|source)\b[^>]*>", flags=re.IGNORECASE)
MEDIA_URL_ATTRIBUTE = re.compile(r"(\s(src|srcset|poster)=\")([^\"]*)(\")", flags=re.IGNORECASE)
# A candidate URL in a srcset: it does not start or end with a comma, which separate the candidates.
# See https://html.spec.whatwg.org/multipage/images.html#srcset-attributes
SRCSET_URL = re.compile(r"(^|,)(\s*)([^\s,](?:\S*[^\s,])?)")


def is_external(url: str) -> bool:
    """
    Test if a url points outside of the site, or embeds its content (like 'data:image/png;base64,...').
    """
    return bool(EXTERNAL_URL.match(url))


def is_attachment(url: str) -> bool:
    """
    If URL points to an attachment.
    """
    ext = splitext(urlparse(url).path)[1]
    return ext not in ["", ".html", ".md"]


def get_page_key(page_url: str) -> str:
    """
    Get the page key.

    Used to prepend a unique key to internal anchorlinks,
    so when we combine all pages into one, we don't get conflicting (duplicate) URLs

    Works the same when use_directory_urls is set to true or false in mkdocs.yml

    Examples
        get_page_key('index.html') --> 'index'
        get_page_key('/') --> 'index'
        get_page_key('abc/') --> 'abc'
        get_page_key('abc.html') --> 'abc'
        get_page_key('.') --> 'index'
    """
    page_key = page_url.lower().strip().rstrip("/").replace(".html", "").replace("/", "-").lstrip("-")
    # '.' is the site root, for example a '../' link from a page at 'abc/'
    if page_key in ("", "."):
        return "index"
    return page_key


def get_url_from_root(target_link: str, current_page_url: str) -> str:
    """
    Updates a URL relative to the current page to be relative to the root of the site instead.
    """
    return posixpath.normpath(posixpath.join(posixpath.dirname(current_page_url), target_link))


def get_url_from_print_page(url_from_root: str, print_page_url: str) -> str:
    """
    Updates a URL relative to the root of the site to be relative to the print page instead.

    Examples
        get_url_from_print_page('img.png', 'print_page.html') --> 'img.png'
        get_url_from_print_page('img.png', 'print_page/') --> '../img.png'
        get_url_from_print_page('img.png', 'fr/print_page/') --> '../../img.png'
    """
    if url_from_root.startswith("/"):
        return url_from_root
    root_from_print_page = posixpath.relpath(".", posixpath.dirname(print_page_url) or ".")
    if root_from_print_page == ".":
        return url_from_root
    return posixpath.join(root_from_print_page, url_from_root)


def _prefix_attribute_value(regex: re.Pattern, page_html: str, prefix: str) -> str:
    """
    Prefix the attribute value captured as the second group of `regex`.
    """
    return regex.sub(lambda m: f"{m.group(1)}{prefix}{m.group(2)}{m.group(3)}", page_html)


def get_page_url_from_print_page(url: str, page_url: str, print_page_url: str) -> str:
    """
    Updates a link to another page, relative to the current page, to be relative to the print page instead.

    Examples
        get_page_url_from_print_page('../z/#x', 'a/', 'print_page/') --> '../z/#x'
        get_page_url_from_print_page('../', 'a/', 'print_page/') --> '..'
    """
    if url.startswith("/"):
        return url
    path, hash_sign, anchor = url.partition("#")
    target = get_url_from_root(path, page_url)
    if target == ".":
        target = ""
    elif path.endswith("/"):
        target += "/"
    return get_relative_url(target, print_page_url) + hash_sign + anchor


def fix_href_links(
    page_html: str,
    page_key: str,
    page_url: str,
    print_page_url: str = "print_page.html",
    printed_keys: set[str] | None = None,
) -> str:
    """
    Changes internal href HTML links to (anchor) links within the print page.

    Links to pages that are not on the print page (see `printed_keys`, by default all pages are)
    keep pointing to that page.
    """

    def replace(m: re.Match) -> str:
        url = html.unescape(m.group(2))

        if is_external(url) or url == "#":
            return m.group()
        elif is_attachment(url):
            url = get_url_from_print_page(get_url_from_root(url, page_url), print_page_url)
        elif url.startswith("#"):
            # This is an anchor link within a mkdocs page
            url = f"#{page_key}-{url[1:]}"
        else:
            # This is a link to another mkdocs page
            # url 'a/#anchor-link' becomes '#a-anchor-link'
            # url '../Section2' with page_url 'Chapter1/Section1/' becomes '#chapter1-section2'
            target_page, _, anchor = get_url_from_root(url, page_url).partition("#")
            target_key = get_page_key(target_page)
            if target_key == get_page_key(print_page_url):
                # A link to the print page goes to the start of its content
                url = "#print-site-page"
            elif printed_keys is not None and target_key not in printed_keys:
                url = get_page_url_from_print_page(url, page_url, print_page_url)
            else:
                url = f"#{target_key}-{anchor}" if anchor else f"#{target_key}"

        # Insert back any HTML between '<a' and 'href=', like "class='id'"
        other_html = m.group(1)
        if other_html is None:
            return f'<a href="{url}"'
        return f'<a {other_html.rstrip()} href="{url}"'

    return HREF_LINK.sub(replace, page_html)


def update_anchor_ids(page_html: str, page_key: str) -> str:
    """
    Changes ids to make sure they are unique within the print page, like links to them (see `fix_href_links`).

    For example, changes id="anchor" to id="pagename-anchor".
    """
    return _prefix_attribute_value(ELEMENT_ID, page_html, f"{page_key}-")


def add_code_block_ids(page_html: str, page_key: str) -> str:
    """
    Give each code block a unique id.

    mkdocs-material's copy button and code annotations find a code block by the id of its closest parent,
    which on the print page is the section of the page, shared by all code blocks of a page.
    """
    counter = itertools.count(1)
    return CODE_BLOCK_WITHOUT_ID.sub(
        lambda m: f'<div class="{m.group(1)}" id="{page_key}-__highlight_{next(counter)}">', page_html
    )


def fix_tabbed_content(page_html: str, page_key: str) -> str:
    """
    Make the linked <input> and <label> elements of tabbed content unique within the print page.

    The id of the <input> is changed by `update_anchor_ids`.

    <input checked="checked" id="__tabbed_1_1" name="__tabbed_1" type="radio">
    <label for="__tabbed_1_1">C</label>

    becomes:

    <input checked="checked" id="{page_key}-__tabbed_1_1" name="{page_key}-__tabbed_1" type="radio">
    <label for="{page_key}-__tabbed_1_1">C</label>
    """
    page_html = _prefix_attribute_value(INPUT_NAME, page_html, f"{page_key}-")
    return _prefix_attribute_value(LABEL_FOR, page_html, f"{page_key}-")


def fix_image_src(page_html: str, page_url: str, print_page_url: str) -> str:
    """
    Update the src, srcset and poster URLs of images, video and audio to be relative to the print page.

    This is because flattening all pages into 1 print page will break any relative links.
    """

    def fix_url(url: str) -> str:
        if not url or is_external(url):
            return url
        return get_url_from_print_page(get_url_from_root(url, page_url), print_page_url)

    def fix_attribute(m: re.Match) -> str:
        value = m.group(3)
        if m.group(2).lower() == "srcset":
            value = SRCSET_URL.sub(lambda c: f"{c.group(1)}{c.group(2)}{fix_url(c.group(3))}", value)
        else:
            value = fix_url(value)
        return f"{m.group(1)}{value}{m.group(4)}"

    return MEDIA_TAG.sub(lambda m: MEDIA_URL_ATTRIBUTE.sub(fix_attribute, m.group()), page_html)


def fix_internal_links(
    page_html: str, page_url: str, print_page_url: str, heading_number: str, printed_keys: set[str] | None = None
) -> str:
    """
    Make the HTML of a page work inside the print page, and wrap it in a section with the page key as id.

    `printed_keys` are the keys of the pages on the print page (see `fix_href_links`).

    This ensures internal links all point to locations inside the print page.
    See also https://www.mkdocs.org/user-guide/configuration/?#use_directory_urls
    """
    page_key = get_page_key(page_url)

    page_html = fix_href_links(page_html, page_key, page_url, print_page_url, printed_keys)
    page_html = update_anchor_ids(page_html, page_key)
    page_html = fix_tabbed_content(page_html, page_key)
    page_html = add_code_block_ids(page_html, page_key)
    page_html = fix_image_src(page_html, page_url, print_page_url)

    return f'<section class="print-page" id="{page_key}" heading-number="{heading_number}">{page_html}</section>'
