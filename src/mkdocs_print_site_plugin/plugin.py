import contextlib
import logging
import os
import re
import sys

from mkdocs.commands.build import get_context
from mkdocs.config import config_options
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin, CombinedEvent, event_priority
from mkdocs.structure.files import File, InclusionLevel
from mkdocs.structure.pages import Page
from mkdocs.utils import copy_file, get_relative_url, write_file

from mkdocs_print_site_plugin.renderer import Renderer
from mkdocs_print_site_plugin.urls import is_external
from mkdocs_print_site_plugin.utils import (
    get_i18n_locale_dir,
    get_i18n_plugin,
    get_print_page_alternates,
    get_theme_css,
    get_theme_name,
    prepend_once,
)

logger = logging.getLogger("mkdocs.plugins")

HERE = os.path.dirname(os.path.abspath(__file__))

LAZY_LOADING = re.compile(r"(<img\b[^>]*?)\s+loading=\"lazy\"", flags=re.IGNORECASE)


def remove_lazy_loading(html: str) -> str:
    """
    Load all images right away, so they are there when printing.
    """
    return LAZY_LOADING.sub(r"\1", html)


def add_print_site_js_calls(html: str, js_calls: list[str]) -> str:
    """
    Call functions from print-site.js once the print page is loaded.
    """
    script = (
        "<script type=\"text/javascript\">document.addEventListener('DOMContentLoaded', function () {"
        + "".join(f"{call}();" for call in js_calls)
        + "})</script>"
    )
    return html.replace("</head>", script + "</head>", 1)


def get_blog_structure(config) -> tuple[dict[int, list], set[int]]:
    """
    Return the posts of each mkdocs-material blog, and the blog views to leave out of the print page.

    The blog renders its list of posts in a template, so the blog page itself only has its own content.
    Its posts are not in the navigation. The archive, category and pagination views only list posts.

    Pages are keyed by `id()`, because MkDocs pages are not hashable.
    """
    page_children: dict[int, list] = {}
    skipped_pages: set[int] = set()
    for name, plugin in config["plugins"].items():
        blog = getattr(plugin, "blog", None)
        if name.split(" #")[0] not in ("blog", "material/blog") or blog is None:
            continue
        page_children[id(blog)] = list(blog.posts)
        views = [blog]
        while views:
            view = views.pop()
            skipped_pages.update(id(page) for page in view.pages)
            if view is not blog:
                skipped_pages.add(id(view))
            views.extend(view.views)
        skipped_pages.discard(id(blog))
    return page_children, skipped_pages


class PrintSitePlugin(BasePlugin):
    """
    MkDocs Plugin class for combining all site pages into a single page.

    State is built up over the events of a build:

    - on_config: template paths, assets added to 'extra_css' and 'extra_javascript'
    - on_files: the print page and its renderer
    - on_nav: the navigation, which determines the pages and their order
    - on_page_context: the final HTML of each page, saved as `page.html`
    - on_post_build: the print page is rendered and written

    mkdocs-static-i18n runs on_files to on_post_build again for each language, with the same config.
    """

    config_scheme = (
        ("add_to_navigation", config_options.Type(bool, default=False)),
        ("print_page_title", config_options.Type(str, default="Print Site")),
        ("print_page_basename", config_options.Type(str, default="print_page")),
        ("add_table_of_contents", config_options.Type(bool, default=True)),
        ("toc_title", config_options.Type(str, default=None)),
        ("toc_depth", config_options.Type(int, default=3)),
        ("add_full_urls", config_options.Type(bool, default=False)),
        ("enumerate_headings", config_options.Type(bool, default=True)),
        ("enumerate_headings_depth", config_options.Type(int, default=6)),
        ("enumerate_figures", config_options.Type(bool, default=True)),
        ("add_cover_page", config_options.Type(bool, default=False)),
        ("cover_page_template", config_options.Type(str, default="")),
        ("add_print_site_banner", config_options.Type(bool, default=False)),
        ("print_site_banner_template", config_options.Type(str, default="")),
        ("path_to_pdf", config_options.Type(str, default="")),
        ("include_css", config_options.Type(bool, default=True)),
        ("enabled", config_options.Type(bool, default=True)),
        ("exclude", config_options.Type(list, default=[])),
    )

    def on_config(self, config, **kwargs):
        if not self.config.get("enabled"):
            return config

        for option in ("toc_depth", "enumerate_headings_depth"):
            if not 1 <= self.config.get(option) <= 6:
                raise PluginError(f"[mkdocs-print-site] '{option}' should be between 1 and 6")

        if self.config.get("toc_title") is None:
            self.config["toc_title"] = config.get("mdx_configs", {}).get("toc", {}).get("title", "Table of Contents")

        self._warn_about_config(config)

        self.cover_page_template_path = ""
        if self.config.get("add_cover_page"):
            self.cover_page_template_path = self._template_path(config, "cover_page_template", "cover_page.tpl")
        self.banner_template_path = ""
        if self.config.get("add_print_site_banner"):
            self.banner_template_path = self._template_path(config, "print_site_banner_template", "print_site_banner.tpl")

        prepend_once(config["extra_javascript"], ["js/print-site.js"])

        if self.config.get("include_css"):
            theme_css = get_theme_css(config)
            if theme_css:
                prepend_once(config["extra_css"], [f"css/{theme_css[0]}"])
            else:
                logger.warning(
                    f"[mkdocs-print-site] Theme '{get_theme_name(config)}' not yet supported\n"
                    "which means print margins and page breaks might be off. Feel free to open an issue!\n"
                    "For a custom theme, set the 'include_css: false' option and add your own CSS "
                    "using 'extra_css' in mkdocs.yml."
                )
            prepend_once(config["extra_css"], ["css/print-site.css"])

        return config

    def _warn_about_config(self, config) -> None:
        # Other plugins can alter the navigation and pages, so 'print-site' should be the last plugin.
        # Hooks are added to the end of the plugins. mkdocs-material's group plugin adds the plugins
        # it enables after all others, and its projects plugin adds itself to each sub-project.
        grouped = [
            id(grouped_plugin)
            for name, plugin in config["plugins"].items()
            if name.split(" #")[0] in ("group", "material/group")
            for grouped_plugin in getattr(plugin, "plugins", {}).values()
        ]
        plugin_names = [
            name.split(" #")[0]
            for name, plugin in config["plugins"].items()
            if id(plugin) not in grouped and name.split(" #")[0] != "material/projects"
        ]
        hooks = config.get("hooks")
        hook_count = len(hooks) if isinstance(hooks, dict) else 0
        # 'print-site' is not in the list when the group plugin enables it, which also puts it last
        if "print-site" in plugin_names and plugin_names.index("print-site") != len(plugin_names) - 1 - hook_count:
            logger.warning(
                "[mkdocs-print-site] 'print-site' should be defined as the *last* plugin, "
                "to ensure the print page has any changes other plugins make. "
                "Please update the 'plugins:' section in your mkdocs.yml"
            )

        if "--dirty" in sys.argv or "--dirtyreload" in sys.argv:
            logger.warning(
                "[mkdocs-print-site] The print page only includes the pages that changed "
                "when using the --dirty option."
            )

        # With mkdocs-material's 'toc.integrate', the page TOC is rendered inside the
        # left navigation, which only happens for pages that are in the navigation.
        if (
            self.config.get("add_table_of_contents")
            and not self.config.get("add_to_navigation")
            and "toc.integrate" in (config.theme.get("features") or [])
        ):
            logger.warning(
                "[mkdocs-print-site] The table of contents on the print page will be empty, "
                "because mkdocs-material's 'toc.integrate' feature only renders a table of contents "
                "for pages in the navigation. Set 'add_to_navigation: true' to fix this."
            )

    def _template_path(self, config, option: str, default_template: str) -> str:
        """
        Return the absolute path of a template set in `option`, relative to mkdocs.yml.
        """
        if self.config.get(option) == "":
            return os.path.join(HERE, "templates", default_template)
        path = os.path.join(os.path.dirname(config["config_file_path"]), self.config.get(option))
        if not os.path.exists(path):
            raise PluginError(
                f"[mkdocs-print-site] Path specified in '{option}' not found: {path}\n"
                "Make sure to use a path relative to your mkdocs.yml file."
            )
        return path

    # Run after mkdocs-static-i18n (priority -100), which replaces the files with those of the current language
    @event_priority(-110)
    def on_files(self, files, config, **kwargs):
        """
        Create the print page.

        This happens here instead of in on_config, so that other plugins
        (like mkdocs-static-i18n) have finished changing the config.

        The print page is added to the files, so links to it in Markdown resolve. It is 'excluded',
        so MkDocs does not read or build it: the plugin writes it in on_post_build.
        """
        if not self.config.get("enabled"):
            return files

        self.print_file = File.generated(
            config, self.config.get("print_page_basename") + ".md", content="", inclusion=InclusionLevel.EXCLUDED
        )
        # mkdocs-static-i18n builds each language again with the same config,
        # writing the pages of non-default languages to a '<locale>/' subfolder.
        # The source path stays the same, so a link to 'print_page.md' finds the print page of each language.
        i18n_locale_dir = get_i18n_locale_dir(config)
        if i18n_locale_dir:
            self.print_file.dest_uri = f"{i18n_locale_dir}/{self.print_file.dest_uri}"
        files.append(self.print_file)
        self.print_page = Page(title=self.config.get("print_page_title"), file=self.print_file, config=config)
        self.print_page.edit_url = None

        self.renderer = Renderer(
            plugin_config=self.config,
            mkdocs_config=config,
            cover_page_template_path=self.cover_page_template_path,
            banner_template_path=self.banner_template_path,
            print_page=self.print_page,
        )

        return files

    def _on_nav(self, nav, config, files):
        # The navigation determines which pages are in the print page, and in what order
        self.nav = nav
        self.files = files

        if self.config.get("add_to_navigation"):
            nav.items.append(self.print_page)
            nav.pages.append(self.print_page)

        return nav

    def _on_nav_default(self, nav, config, files, **kwargs):
        if not self.config.get("enabled") or get_i18n_plugin(config):
            return nav
        return self._on_nav(nav, config, files)

    # mkdocs-static-i18n (priority -100) replaces and translates the navigation
    @event_priority(-110)
    def _on_nav_after_i18n(self, nav, config, files, **kwargs):
        i18n = get_i18n_plugin(config)
        if not self.config.get("enabled") or not i18n:
            return nav
        nav_translations = i18n.current_language_config.nav_translations or {}
        self.print_page.title = nav_translations.get(self.print_page.title, self.print_page.title)
        return self._on_nav(nav, config, files)

    on_nav = CombinedEvent(_on_nav_default, _on_nav_after_i18n)

    # Run after other plugins (like mkdocs-material's blog and projects plugins) add filters to the environment
    @event_priority(-100)
    def on_env(self, env, config, files, **kwargs):
        # The print page is rendered with the same template environment as the other pages
        self.env = env
        return env

    def on_page_content(self, html, page, config, files, **kwargs):
        if not self.config.get("enabled"):
            return html

        # Link to the PDF version of the entire site on a page.
        pdf_url = self.config.get("path_to_pdf")
        if pdf_url:
            page.url_to_pdf = pdf_url if is_external(pdf_url) else get_relative_url(pdf_url, page.file.url)

        return html

    def on_page_context(self, context, page, config, nav, **kwargs):
        if not self.config.get("enabled"):
            return context

        # Save the HTML of each page for the print page. Plugins can still change page content
        # after on_page_content: mkdocs-material's tags plugin fills in tag listings,
        # and mkdocs-autorefs resolves cross-references, during on_env.
        # See https://github.com/timvink/mkdocs-print-site-plugin/issues/130
        page.html = page.content

        # Relative link to the print page, to add a print button to a theme
        page.url_to_print_page = self.print_file.url_relative_to(page.file)

        return context

    # Run before mkdocs-material's privacy plugin (priority 50) finishes downloading external assets
    @event_priority(60)
    def on_post_build(self, config, **kwargs):
        if not self.config.get("enabled"):
            return

        self._copy_assets(config)

        page_children, skipped_pages = get_blog_structure(config)
        self.print_page.content, self.print_page.toc = self.renderer.write_combined(
            self.nav.items, page_children=page_children, skipped_pages=skipped_pages
        )

        # Build the template context the same way MkDocs does for a regular page
        # See https://github.com/timvink/mkdocs-print-site-plugin/issues/73
        context = get_context(self.nav, self.files, config, self.print_page)
        context = config.plugins.on_template_context(context, template_name="main.html", config=config)
        template = self.env.get_template("main.html")
        with self._print_page_alternates(config):
            html = template.render(context)

        html = remove_lazy_loading(html)
        html = self._apply_plugin_compatibility(html, config)

        js_calls = ["remove_material_navigation", "remove_mkdocs_theme_navigation"]
        if self.config.get("add_table_of_contents"):
            js_calls.append("generate_toc")
        html = add_print_site_js_calls(html, js_calls)

        write_file(html.encode("utf-8", errors="xmlcharrefreplace"), self.print_page.file.abs_dest_path)

    def _copy_assets(self, config) -> None:
        assets = {"js/print-site.js": os.path.join(HERE, "js", "print-site.js")}
        if self.config.get("include_css"):
            assets["css/print-site.css"] = os.path.join(HERE, "css", "print-site.css")
            theme_css = get_theme_css(config)
            if theme_css:
                name, source = theme_css
                assets[f"css/{name}"] = source
        for destination, source in assets.items():
            copy_file(source, os.path.join(config["site_dir"], destination))

    @contextlib.contextmanager
    def _print_page_alternates(self, config):
        """
        Point the mkdocs-material language selector to the print page of each language.

        mkdocs-static-i18n points it to the last rendered page. It sets 'alternate'
        as an attribute of 'config.extra', which jinja reads before the dict item.
        """
        i18n = get_i18n_plugin(config)
        alternates = getattr(i18n, "extra_alternate", None)
        if not alternates:
            yield
            return

        page_alternates = config.extra.__dict__.get("alternate")
        print_page_url = self.print_file.url.removeprefix(get_i18n_locale_dir(config) + "/")
        locales = {lang.locale for lang in i18n.config.languages if lang.build and not lang.fixed_link}
        config.extra.alternate = get_print_page_alternates(alternates, print_page_url, locales)
        try:
            yield
        finally:
            if page_alternates is None:
                del config.extra.alternate
            else:
                config.extra.alternate = page_alternates

    def _apply_plugin_compatibility(self, html: str, config) -> str:
        """
        Run the parts of other plugins that work on the final HTML of a page.

        MkDocs does not run the on_post_page event for the print page, because it is not a regular page.
        """
        plugins = config["plugins"]

        # mkdocs-charts-plugin adds javascript to every page
        if plugins.get("charts"):
            html = plugins["charts"].add_javascript_variables(html, self.print_page, config)

        # mkdocs-drawio renders the diagrams in on_post_page
        if plugins.get("drawio"):
            html = plugins["drawio"].render_drawio_diagrams(html, self.print_page)

        # mkdocs-material's privacy plugin replaces external assets with local copies in on_post_page
        # See https://github.com/timvink/mkdocs-print-site-plugin/issues/101
        for name, plugin in plugins.items():
            if name.split(" #")[0] in ("privacy", "material/privacy"):
                html = plugin.on_post_page(html, page=self.print_page, config=config) or html

        return html
