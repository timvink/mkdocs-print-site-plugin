[![Actions Status](https://github.com/timvink/mkdocs-print-site-plugin/workflows/pytest/badge.svg)](https://github.com/timvink/mkdocs-print-site-plugin/actions)
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/mkdocs-print-site-plugin)
![PyPI](https://img.shields.io/pypi/v/mkdocs-print-site-plugin)
![PyPI - Downloads](https://img.shields.io/pypi/dm/mkdocs-print-site-plugin)
[![codecov](https://codecov.io/gh/timvink/mkdocs-print-site-plugin/branch/master/graph/badge.svg)](https://codecov.io/gh/timvink/mkdocs-print-site-plugin)
![GitHub contributors](https://img.shields.io/github/contributors/timvink/mkdocs-print-site-plugin)
![PyPI - License](https://img.shields.io/pypi/l/mkdocs-print-site-plugin)

# mkdocs-print-site-plugin

[MkDocs](https://www.mkdocs.org/) plugin that adds a page to your site combining all pages, allowing your site visitors to *File > Print > Save as PDF* the entire site.

## Installation

Install the plugin using `pip3`:

```bash
pip3 install mkdocs-print-site-plugin
```

Next, add the following lines to your `mkdocs.yml`:

```yaml
plugins:
  - search
  - print-site
```

> :warning: Make sure to put `print-site` to the **bottom** of the plugin list. This is because other plugins might alter your site (like the navigation), and you want these changes included in the print page.

> If you have no `plugins` entry in your config file yet, you'll likely also want to add the `search` plugin. MkDocs enables it by default if there is no `plugins` entry set.

## Supported themes

The plugin ships print stylesheets (margins, page breaks, hiding navigation) for the
[mkdocs-material](https://github.com/squidfunk/mkdocs-material),
[mkdocs-materialx](https://github.com/jaywhj/mkdocs-materialx),
[mkdocs](https://www.mkdocs.org/user-guide/choosing-your-theme/#mkdocs) and
[readthedocs](https://www.mkdocs.org/user-guide/choosing-your-theme/#readthedocs) themes.

Other themes will still get a print page, but you'll see a warning that print margins and
page breaks might be off. Feel free to
[open an issue](https://github.com/timvink/mkdocs-print-site-plugin/issues) to request support
for your theme, or write your own stylesheet using the [`include_css`](options.md) option.

## mkdocs-material plugins

The print page works with the built-in [mkdocs-material plugins](https://squidfunk.github.io/mkdocs-material/plugins/), except the [social](https://squidfunk.github.io/mkdocs-material/plugins/social/) plugin, which does not add social cards to the print page. With the [blog](https://squidfunk.github.io/mkdocs-material/plugins/blog/) plugin, the posts follow the blog page, newest first, like on the blog. The archive and category pages are left out, because they only list posts.

## Usage

- Navigate to `/print_page/` or `print_page.html`, or link to it from a page with `[print page](print_page.md)`, like any other page. With [`enabled: false`](options.md), there is no print page, and MkDocs warns about the link.
- Export to standalone HTML (see [export to HTML](how-to/export-HTML.md))
- Export to PDF using your browser using *File > Print > Save as PDF*  (see [export to PDF](how-to/export-PDF.md))

## Which pages are included

The print page combines the Markdown pages in your navigation, in navigation order. Empty pages and pages matching the [`exclude`](options.md) option are left out.
HTML files in the navigation are left out, because they bring their own layout, styles and scripts.
This includes API docs generated as an HTML site, such as by [mkdocs-typedoc](https://github.com/JakubAndrysek/mkdocs-typedoc).
To get those into the print page, generate Markdown instead (for TypeDoc, use [typedoc-plugin-markdown](https://typedoc-plugin-markdown.org/)) and write it to your `docs/` folder.

## Multiple languages

With [mkdocs-static-i18n](https://github.com/ultrabug/mkdocs-static-i18n), every language gets its own print page: `/print_page/` for the default language and `/<language>/print_page/` for the others, such as `/fr/print_page/`. With the mkdocs-material theme, the language selector on a print page links to the print pages of the other languages.
