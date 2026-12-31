"""Production code never imports a `testing` package.

Each area keeps the builders and fakes of its tests in a `testing` package of
its own (ADR 0027), next to the code it serves. They make up data, stand in for
third parties and skip checks, and nothing of that may run in a program. So
only tests import them: a test file (`*.test.py`, `*.test.ts(x)`), a pytest
`conftest.py`, a vitest config, or another module of a `testing` package.
"""

import ast
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_TS_SUFFIXES: Final[tuple[str, ...]] = (
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".js",
    ".mjs",
    ".cjs",
)
_TS_IMPORT: Final[re.Pattern[str]] = re.compile(
    r"""(?:\bfrom\s+|\bimport\s*\(\s*|^\s*import\s+|\brequire\(\s*|\bexport\s+\*\s+from\s+)["']([^"']+)["']""",
    re.MULTILINE,
)
# A module of ours whose path goes through a `testing` package.
_PY_TESTING: Final[re.Pattern[str]] = re.compile(r"^jupiter(_\w+)?\..*\btesting(\.|$)")
_TS_TESTING: Final[re.Pattern[str]] = re.compile(
    r"^(\.|#/|~/|@jupiter/).*(^|/)testing(/|$)"
)


def _tracked(*patterns: str) -> list[str]:
    """The files git keeps under `src/` that match the patterns."""
    return subprocess.run(
        ["git", "ls-files", "--", *(f"src/{pattern}" for pattern in patterns)],
        cwd=_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()


def _is_for_tests(path: str) -> bool:
    name = Path(path).name
    return (
        "testing" in Path(path).parts
        or ".test." in name
        or name == "conftest.py"
        or name.startswith("vitest.")
    )


def _python_imports() -> Iterator[tuple[str, int, str]]:
    """Each import of a production Python file: the file, the line, the module."""
    for path in _tracked("**.py"):
        if _is_for_tests(path):
            continue
        for node in ast.walk(ast.parse((_ROOT / path).read_text(), path)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    yield path, node.lineno, alias.name
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                yield path, node.lineno, node.module


def _ts_imports() -> Iterator[tuple[str, str]]:
    """Each import of a production TypeScript or JavaScript file: the file, what it names."""
    for path in _tracked(*(f"**{suffix}" for suffix in _TS_SUFFIXES)):
        if "node_modules" in Path(path).parts or _is_for_tests(path):
            continue
        for spec in _TS_IMPORT.findall((_ROOT / path).read_text()):
            yield path, spec


def test_finds_the_imports() -> None:
    """A check that finds nothing checks nothing."""
    assert sum(1 for _ in _python_imports()) > 10000
    assert sum(1 for _ in _ts_imports()) > 5000


def test_the_testing_packages_are_found() -> None:
    """The patterns name the packages the tests do import."""
    tests = [path for path in _tracked("**.test.py", "**.test.ts", "**.test.tsx")]
    text = "\n".join(
        (_ROOT / path).read_text() for path in tests[:: max(1, len(tests) // 400)]
    )
    assert re.search(r"from (jupiter\.\S+\.testing\S*) import", text)
    assert re.search(r"""from ["'](#/core/testing/[^"']+)["']""", text)
    assert _PY_TESTING.match("jupiter.core.apps.chores.testing.builders")
    assert _PY_TESTING.match("jupiter.framework.testing")
    assert not _PY_TESTING.match("jupiter.core.test_helper.use_case.clear_all")
    assert _TS_TESTING.match("#/core/testing/render")
    assert _TS_TESTING.match("../testing/page.js")
    assert not _TS_TESTING.match("@testing-library/react")


def test_no_python_program_imports_a_testing_package() -> None:
    """Fails with each production import of a `testing` package."""
    wrong = [
        f"{path}:{line} {name}"
        for path, line, name in _python_imports()
        if _PY_TESTING.match(name)
    ]
    assert wrong == [], f"only tests may import these: {wrong}"


def test_no_ts_program_imports_a_testing_package() -> None:
    """Fails with each production import of a `testing` folder."""
    wrong = [
        f"{path} {spec}" for path, spec in _ts_imports() if _TS_TESTING.match(spec)
    ]
    assert wrong == [], f"only tests may import these: {wrong}"
