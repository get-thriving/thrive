"""Tests for the utilities."""

import importlib
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from jupiter.framework.utils.utils import find_all_modules


@pytest.fixture()
def package_tree(tmp_path: Path) -> Iterator[str]:
    """A package with a module, a subpackage and a `testing` package.

    The `testing` package imports what is not installed, as a test-only
    dependency is not in a deployed service.
    """
    root = tmp_path / "a_package"
    (root / "sub").mkdir(parents=True)
    (root / "testing").mkdir()
    (root / "__init__.py").write_text("")
    (root / "thing.py").write_text("")
    (root / "thing.test.py").write_text("import not_installed_anywhere\n")
    (root / "sub" / "__init__.py").write_text("")
    (root / "sub" / "other.py").write_text("")
    (root / "testing" / "__init__.py").write_text("import not_installed_anywhere\n")
    (root / "testing" / "builders.py").write_text("")
    sys.path.insert(0, str(tmp_path))
    try:
        yield "a_package"
    finally:
        sys.path.remove(str(tmp_path))
        for name in [n for n in sys.modules if n.split(".")[0] == "a_package"]:
            del sys.modules[name]


def test_finds_the_modules_of_every_package(package_tree: str) -> None:
    """Modules and subpackages are found, all the way down."""
    modules = find_all_modules(importlib.import_module(package_tree))

    assert sorted(m.__name__ for m in modules) == [
        "a_package.sub",
        "a_package.sub.other",
        "a_package.thing",
    ]


def test_never_imports_a_testing_package(package_tree: str) -> None:
    """What tests are built on stays out of a running service."""
    find_all_modules(importlib.import_module(package_tree))

    assert "a_package.testing" not in sys.modules
