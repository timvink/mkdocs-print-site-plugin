"""
Module to assist exclude certain files being processed by plugin.

Inspired by https://github.com/apenwarr/mkdocs-exclude
"""

import fnmatch


def exclude(path: str, exclude_patterns: list[str]) -> bool:
    """
    Check if a path matches one of the glob patterns, or is inside a folder that does.

    A pattern ending with '/' matches a folder and everything in it.
    """
    path = path.replace("\\", "/")
    parts = path.split("/")
    parent_folders = ["/".join(parts[:i]) for i in range(1, len(parts))]

    for pattern in exclude_patterns:
        pattern = pattern.replace("\\", "/")
        if pattern.endswith("/"):
            if path.startswith(pattern):
                return True
        elif fnmatch.fnmatch(path, pattern) or any(fnmatch.fnmatch(folder, pattern) for folder in parent_folders):
            return True

    return False
