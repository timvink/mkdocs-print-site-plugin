"""
Tests on the theme-specific print CSS files that are shipped with this plugin.
"""

import os
import re
from types import SimpleNamespace

import pytest

from mkdocs_print_site_plugin.utils import get_theme_css


def theme_config(name, dirs=()):
    return {"theme": SimpleNamespace(name=name, dirs=list(dirs))}


@pytest.mark.parametrize(
    "config, name, source",
    [
        (theme_config("material"), "print-site-material.css", "print-site-material.css"),
        # mkdocs-materialx is a fork of mkdocs-material with the same templates and md-* classes
        (theme_config("materialx"), "print-site-materialx.css", "print-site-material.css"),
        (theme_config("readthedocs"), "print-site-readthedocs.css", "print-site-readthedocs.css"),
        # 'theme.name: null' with a custom_dir that overrides material
        (theme_config(None, ["/site/overrides", "/venv/material"]), "print-site-material.css", "print-site-material.css"),
    ],
)
def test_get_theme_css(config, name, source):
    site_name, source_path = get_theme_css(config)
    assert site_name == name
    assert os.path.basename(source_path) == source


def test_unsupported_theme_has_no_css():
    assert get_theme_css(theme_config("windmill")) is None


def test_no_mkdocs_material_runtime_dependency():
    """
    mkdocs-material must not be a runtime dependency.

    It is not imported anywhere, and it makes it impossible to use forks like
    mkdocs-materialx, which install into the same 'material' package directory.

    See https://github.com/timvink/mkdocs-print-site-plugin/issues/149
    """
    with open("pyproject.toml", encoding="utf-8") as f:
        pyproject = f.read()

    dependencies = re.search(r"^dependencies\s*=\s*\[(.*?)\]", pyproject, flags=re.DOTALL | re.MULTILINE)
    assert dependencies is not None, "Could not find 'dependencies' in pyproject.toml"
    assert "mkdocs-material" not in dependencies.group(1)


def test_list_styles_only_apply_to_the_toc():
    """
    The table of contents removes list indentation and bullets, lists in the page content keep them.
    """
    with open("src/mkdocs_print_site_plugin/css/print-site.css", encoding="utf-8") as f:
        css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.DOTALL)
    for selectors in re.findall(r"([^{}]+)\{", css):
        for selector in selectors.split(","):
            if re.search(r"\b(ul|ol|li)\b", selector):
                assert "#print-page-toc" in selector, selector
