import logging
import re

import jinja2
from mkdocs.structure.pages import Page
from mkdocs.structure.toc import AnchorLink, TableOfContents

from mkdocs_print_site_plugin.exclude import exclude
from mkdocs_print_site_plugin.urls import fix_internal_links, get_page_key

logger = logging.getLogger("mkdocs.plugins")

FIRST_HEADING = re.compile(r"<h[1-6]", flags=re.IGNORECASE)
HEADING_TAG = re.compile(r"<h([1-6])\b(?![^>]*\saria-level=)", flags=re.IGNORECASE)


def get_section_id(section_number: str) -> str:
    return f"section-{section_number.replace('.', '-')}"


def id_selector(element_id: str) -> str:
    """
    CSS selector for an element id. Page keys like '01-intro' or 'v1.0' are not valid in an '#id' selector.
    """
    escaped = element_id.replace("\\", "\\\\").replace('"', '\\"')
    return f'[id="{escaped}"]'


def nest_headings(html: str, level: int) -> str:
    """
    Set 'aria-level' on headings to their depth in the print page, `level` levels deeper than their tag.

    Every page in the print page starts with a h1, also pages inside sections. With 'aria-level'
    a page's headings nest under its section, for screen readers and for the outline (bookmarks) of PDFs.
    """
    if level == 0:
        return html
    return HEADING_TAG.sub(lambda m: f'{m.group(0)} aria-level="{int(m.group(1)) + level}"', html)


class Renderer:
    """
    Renders the HTML and table of contents of the print page from the site navigation.
    """

    def __init__(
        self,
        plugin_config,
        mkdocs_config=None,
        cover_page_template_path="",
        banner_template_path="",
        print_page=None,
    ):
        self.plugin_config = plugin_config
        self.mkdocs_config = mkdocs_config or {}
        self.cover_page_template_path = cover_page_template_path
        self.banner_template_path = banner_template_path
        self.print_page = print_page

    def write_combined(
        self, nav_items: list, page_children: dict[int, list] | None = None, skipped_pages: set[int] | None = None
    ) -> tuple[str, TableOfContents]:
        """
        Combine the HTML of all pages in the navigation into one, and build its table of contents.

        `page_children` adds pages after a page that are not in the navigation (keyed by `id()` of the page),
        and `skipped_pages` leaves pages out (by `id()`). See `get_blog_structure`.
        """
        self.page_children = page_children or {}
        self.skipped_pages = skipped_pages or set()
        enabled_classes = []
        if self.plugin_config.get("add_full_urls"):
            enabled_classes.append("print-site-add-full-url")
        if self.plugin_config.get("enumerate_headings"):
            enabled_classes.append("print-site-enumerate-headings")
        if self.plugin_config.get("enumerate_figures"):
            enabled_classes.append("print-site-enumerate-figures")

        # Wrap entire print page in a div, so CSS can apply to the print page only
        html = f'<div id="print-site-page" class="{" ".join(enabled_classes)}">'

        if self.plugin_config.get("add_cover_page"):
            html += f'<section id="print-site-cover-page">{self._render_template(self.cover_page_template_path)}</section>'
        if self.plugin_config.get("add_print_site_banner"):
            html += f'<div id="print-site-banner">{self._render_template(self.banner_template_path)}</div>'

        heading_styles: list[str] = []
        # The pages that are printed, by `id()`. A section can also be a page, see `_printable`
        self.printed_pages: dict[int, Page] = {}
        printable = self._printable(nav_items)
        self.printed_keys = {get_page_key(page.url) for page in self.printed_pages.values()}
        items_html, anchor_links = self._render_items(printable, heading_styles)

        if self.plugin_config.get("add_table_of_contents"):
            anchor_links = self._limit_depth(anchor_links, self.plugin_config.get("toc_depth"))
            html += self._toc(anchor_links)

        html += items_html
        html += "</div>"
        html += "<style>" + "\n".join(heading_styles) + "</style>"

        return html, TableOfContents(anchor_links)

    def _printable(self, items: list) -> list:
        """
        Return the navigation items that go into the print page, as (item, children) pairs.

        Leaves out the print page, excluded or empty pages, pages that are not Markdown,
        links, and sections without printable pages.

        A section can also be a page, like a section index page of mkdocs-section-index.
        It is printed as a page followed by the section's items, or as a section if its page is left out.
        """
        printable = []
        for item in items:
            children = list(self.page_children.get(id(item), []))
            if item.is_section:
                children += item.children
            if item.is_page and self._is_printable_page(item):
                self.printed_pages[id(item)] = item
                printable.append((item, self._printable(children)))
            elif item.is_section:
                children = self._printable(children)
                if children:
                    printable.append((item, children))
        return printable

    def _is_printable_page(self, page) -> bool:
        if page is self.print_page or id(page) in self.skipped_pages:
            return False
        src_path = page.file.src_path.replace("\\", "/")
        if exclude(src_path, self.plugin_config.get("exclude") or []):
            logger.debug(f"[mkdocs-print-site] Excluding page '{src_path}'")
        elif not page.file.is_documentation_page():
            # Such as the HTML site generated by mkdocs-typedoc
            # See https://github.com/timvink/mkdocs-print-site-plugin/issues/124
            logger.info(f"[mkdocs-print-site] '{src_path}' is not a Markdown page and is not included in the print page")
        elif not hasattr(page, "html"):
            # MkDocs did not render this page, for example with 'mkdocs serve --dirty'
            logger.debug(f"[mkdocs-print-site] '{src_path}' was not rendered and is not included in the print page")
        elif page.html == "":
            logger.warning(f"[mkdocs-print-site] {src_path} is empty and will be ignored")
        else:
            return True
        return False

    def _render_items(
        self, items: list, heading_styles: list[str], level: int = 0, prefix: str = ""
    ) -> tuple[str, list[AnchorLink]]:
        """
        Render (item, children) pairs from `_printable`, numbering them by their position in the navigation.

        Appends the CSS that enumerates headings to `heading_styles`.
        """
        items_html = ""
        anchor_links = []

        for i, (item, children) in enumerate(items, start=1):
            number = f"{prefix}{i}"
            enumerate_item = self.plugin_config.get("enumerate_headings") and number.count(".") < self._enum_depth()
            title = f"{number} {item.title}" if enumerate_item else item.title

            if id(item) not in self.printed_pages:
                item_id = get_section_id(number)
                items_html += (
                    f"<section class='print-page md-section' id='{item_id}' heading-number='{number}'>"
                    f"{nest_headings('<h1>', level)}{item.title}<a class='headerlink' href='#{item_id}' title='Permanent link'></a></h1>"
                )
                children_html, children_links = self._render_items(children, heading_styles, level + 1, number + ".")
                items_html += children_html + "</section>"
            else:
                item_id = get_page_key(item.url)
                items_html += fix_internal_links(
                    nest_headings(self._page_html(item, item_id), level),
                    item.url,
                    print_page_url=self.print_page.url,
                    heading_number=number,
                    printed_keys=self.printed_keys,
                )
                heading_styles.append(self._inner_heading_styles(item_id, number, level))
                children_html, children_links = self._render_items(children, heading_styles, level + 1, number + ".")
                items_html += children_html

            if enumerate_item:
                heading_styles.append(f".print-site-enumerate-headings {id_selector(item_id)} > h1:before {{ content: '{number} ' }}")
            link = AnchorLink(title, item_id, level)
            link.children = children_links
            anchor_links.append(link)

        return items_html, anchor_links

    def _page_html(self, page, page_key: str) -> str:
        page_html = page.html

        # Every page in the print page starts with a h1, so it gets a title and a number
        first_heading = FIRST_HEADING.search(page_html)
        if first_heading is None or first_heading.group().lower() != "<h1":
            page_html = f'<h1 id="{page_key}">{page.title}</h1>{page_html}'
            # Not a warning for pages without headings, which would fail builds with 'strict: true'
            log = logger.info if first_heading is None else logger.warning
            log(
                f"[mkdocs-print-site] '{page.file.src_path}' file is missing a leading h1 tag. "
                f"Added to the print-page with title '{page.title}'"
            )

        # Support mkdocs-material tags
        # See https://squidfunk.github.io/mkdocs-material/plugins/tags
        tags = (page.meta or {}).get("tags")
        if tags:
            page_html = "<nav class='md-tags'>" + "".join(f"<span class='md-tag'>{tag}</span>" for tag in tags) + "</nav>" + page_html

        return page_html

    def _enum_depth(self) -> int:
        return self.plugin_config.get("enumerate_headings_depth") or 6

    def _inner_heading_styles(self, page_id: str, number: str, level: int) -> str:
        """
        CSS that continues the numbering of a page on the headings inside it.

        If a page has number 3.2.1, its first h2 becomes 3.2.1.1, the h3 below it 3.2.1.1.1, etc.
        Headings are numbered as long as their number has at most 'enumerate_headings_depth' parts.
        """
        deepest = self._enum_depth() - level
        selector = f".print-site-enumerate-headings {id_selector(page_id)}"
        # The page number is unique and, unlike the page key, always valid in a counter name
        counter = f"counter-{number.replace('.', '-')}-h"
        styles = []
        for h in range(2, deepest + 1):
            counters = " '.' ".join(f"counter({counter}{k})" for k in range(2, h + 1))
            deeper_counters = " ".join(f"{counter}{k}" for k in range(h + 1, deepest + 1))
            counter_reset = f"counter-reset: {deeper_counters}; " if deeper_counters else ""
            styles.append(
                f"{selector} h{h}:before {{ content: '{number}.' {counters} ' ' }}\n"
                f"{selector} h{h} {{ {counter_reset}counter-increment: {counter}{h} }}"
            )
        return "\n".join(styles)

    @staticmethod
    def _limit_depth(anchor_links: list[AnchorLink], depth: int) -> list[AnchorLink]:
        """
        Drop table of contents entries nested deeper than `depth` levels.
        """
        for link in anchor_links:
            if link.level + 1 >= depth:
                link.children = []
            else:
                Renderer._limit_depth(link.children, depth)
        return anchor_links

    def _render_template(self, path: str) -> str:
        with open(path, encoding="utf-8-sig") as f:
            template = jinja2.Environment().from_string(f.read())
        return template.render(config=self.mkdocs_config, page=self.print_page)

    def _toc(self, anchor_links: list[AnchorLink]) -> str:
        """
        The table of contents of the print version, at the start of the print page.
        """
        return (
            '<section class="print-page"><div id="print-page-toc"><nav role="navigation" class="print-page-toc-nav">'
            f'<h1 class="print-page-toc-title">{self.plugin_config.get("toc_title")}</h1>'
            f"{self._toc_list(anchor_links)}</nav></div></section>"
        )

    @staticmethod
    def _toc_list(anchor_links: list[AnchorLink]) -> str:
        # Titles are inserted as is, like themes render page titles: a title from a heading is already HTML-escaped
        if not anchor_links:
            return ""
        items = "".join(
            f'<li><a href="#{link.id}">{link.title}</a>{Renderer._toc_list(link.children)}</li>'
            for link in anchor_links
        )
        return f"<ul>{items}</ul>"
