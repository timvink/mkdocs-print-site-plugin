import pytest

from mkdocs_print_site_plugin.exclude import exclude


@pytest.mark.parametrize(
    "path, patterns, excluded",
    [
        ("index.md", [], False),
        ("index.md", ["index.md"], True),
        ("index.md", ["*.md"], True),
        ("folder/index.md", ["*.md"], True),
        ("folder\\index.md", ["*.md"], True),
        ("folder/index.md", ["folder/*"], True),
        ("folder/index.md", ["folder"], True),
        ("folder/index.md", ["folder/"], True),
        ("a/folder/index.md", ["*/folder"], True),
        ("subfolder/index.md", ["folder/*"], False),
        ("subfolder/index.md", ["folder/"], False),
        ("folder.md", ["folder/"], False),
    ],
)
def test_exclude(path, patterns, excluded):
    assert exclude(path, patterns) == excluded
