import os


def get_theme_name(config) -> str:
    """
    Determine theme name from the config.

    Supports the case when using overrides (using theme: null)

    Args:
        config: mkdocs config object

    Returns:
        name (str): Name of the mkdocs theme used
    """
    name = config.get("theme").name
    custom_dirs = [os.path.basename(d) for d in config.get("theme").dirs]

    if name:
        return name
    for theme_dir in ("material", "mkdocs"):
        if theme_dir in custom_dirs:
            return theme_dir
    return name


def get_theme_css(config) -> tuple[str, str] | None:
    """
    Return the print CSS file for the theme as (name in the site, path in this package),
    or None when the theme is not supported.
    """
    theme_name = get_theme_name(config)
    # mkdocs-materialx is a fork of mkdocs-material with the same templates and md-* classes
    source_theme = {"materialx": "material"}.get(theme_name, theme_name)
    source = os.path.join(os.path.dirname(os.path.abspath(__file__)), "css", f"print-site-{source_theme}.css")
    if os.path.exists(source):
        return f"print-site-{theme_name}.css", source
    return None


def prepend_once(items: list, new_items: list) -> None:
    """
    Prepend new_items to items in place, skipping those already present.

    MkDocs plugins like mkdocs-static-i18n rebuild with the same config object,
    which runs on_config again.
    """
    items[:0] = [item for item in new_items if item not in items]


def get_i18n_plugin(config):
    """
    Return the mkdocs-static-i18n plugin instance, or None when it is not used.
    """
    i18n = config["plugins"].get("i18n")
    if i18n is None or not hasattr(i18n, "default_language"):
        return None
    return i18n


def get_i18n_locale_dir(config) -> str:
    """
    Return the subfolder that mkdocs-static-i18n writes the current language to.

    Returns an empty string when the plugin is not used, or when building the default language.
    """
    i18n = get_i18n_plugin(config)
    if i18n is None:
        return ""
    current = getattr(i18n, "current_language", None)
    if current is None or current == i18n.default_language:
        return ""
    return current


def get_print_page_alternates(alternates: list, print_page_url: str, locales: set) -> list:
    """
    Point the links of the mkdocs-material language selector to the print page of each language.

    mkdocs-static-i18n sets each link to the root of a language, like '/' or '/fr/'
    (with 'index.html' appended when 'use_directory_urls' is false).

    Args:
        alternates: The 'extra.alternate' entries of the mkdocs config
        print_page_url: URL of the print page relative to the root of a language, like 'print_page/'
        locales: Languages that have a print page. Links for other languages are kept.
    """
    result = []
    for alternate in alternates:
        link = alternate.get("link", "")
        if alternate.get("lang") in locales:
            link = link.removesuffix("index.html")
            if link.endswith("/"):
                alternate = {**alternate, "link": link + print_page_url}
        result.append(alternate)
    return result
