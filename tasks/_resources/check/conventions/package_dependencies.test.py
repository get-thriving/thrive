"""Each package imports only the packages below it.

The layers, from the bottom:

- the framework, which could serve any project, and the generated WebAPI
  clients, which are made from the WebAPI's schema;
- core, which is Thrive: it uses the framework, and the TypeScript core the
  WebAPI client too;
- the programs: the WebAPI and its jobs, which run core's use cases; the CLI;
  the API, the MCP server and the webhooks, which hand what they get on to the
  WebAPI through its client; the web apps; the desktop and mobile shells.

Nothing imports a program, and no program imports another. `_PYTHON` and `_TS`
say what each package may import; a new package has to be placed in them, which
is the moment to decide where it sits. Getting this wrong is easy to miss: an
import that goes the wrong way works, until the package below has to stand on
its own (AGENTS.md, "Framework and core").
"""

import ast
import functools
import json
import re
import subprocess
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Final

import pytest

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)

_FRAMEWORK: Final[str] = "src/alib/py/framework"
_CORE: Final[str] = "src/core"
_PY_CLIENT: Final[str] = "gen/py/webapi-client"
_WEBAPI_JOBS: Final[tuple[str, ...]] = tuple(
    sorted(
        path.parent.relative_to(_ROOT).as_posix()
        for path in (_ROOT / "src/webapi").glob("*-do-all/pyproject.toml")
    )
)

# What each Python package, by its folder, may import of the others.
_PYTHON: Final[dict[str, frozenset[str]]] = {
    _FRAMEWORK: frozenset(),
    _PY_CLIENT: frozenset(),
    _CORE: frozenset({_FRAMEWORK}),
    "src/webapi/srv": frozenset({_FRAMEWORK, _CORE}),
    **{job: frozenset({_FRAMEWORK, _CORE}) for job in _WEBAPI_JOBS},
    "src/cli": frozenset({_FRAMEWORK, _CORE}),
    "src/api": frozenset({_FRAMEWORK, _CORE, _PY_CLIENT}),
    "src/mcp": frozenset({_FRAMEWORK, _CORE, _PY_CLIENT}),
    "src/webhooks": frozenset({_FRAMEWORK, _CORE, _PY_CLIENT}),
    "src/docs": frozenset({_PY_CLIENT}),
    "itests": frozenset({_PY_CLIENT}),
}

# Folders that are no package of their own, by the package whose environment
# runs them: the docs' screenshots are taken from the itests' (see
# `tasks/build/docs-screenshots.sh`), not from the docs' own, which builds the site.
_RUN_BY: Final[dict[str, str]] = {"src/docs/screenshots": "itests"}

# What the programs that reach the domain through the WebAPI take from core:
# how they are configured and how they report, and nothing that does the work.
_CORE_FOR_WEBAPI_CLIENTS: Final[dict[str, tuple[str, ...]]] = {
    program: (
        "jupiter.core.app",
        "jupiter.core.backend_blend",
        "jupiter.core.config",
        "jupiter.core.infra.telemetry",
        "jupiter.core.testing",
        # Checks the signature of what Stripe sends, before handing it on.
        *(
            ("jupiter.core.commerce.stripe_client",)
            if program == "src/webhooks"
            else ()
        ),
    )
    for program in ("src/api", "src/mcp", "src/webhooks")
}

_TS_CLIENT: Final[str] = "gen/ts/webapi-client"
_TS_CORE: Final[str] = "src/core"
_SHELL: Final[str] = "src/shell"

# What each TypeScript package, by its folder, may import of the others.
_TS: Final[dict[str, frozenset[str]]] = {
    _TS_CLIENT: frozenset(),
    _SHELL: frozenset(),
    _TS_CORE: frozenset({_TS_CLIENT}),
    "src/webui": frozenset({_TS_CORE, _TS_CLIENT}),
    "src/published": frozenset({_TS_CORE, _TS_CLIENT}),
    # The landing page takes the colours of Strata from core, and nothing that
    # talks to the WebAPI: it is a static site (ADR 0022).
    "src/landing": frozenset({_TS_CORE}),
    "src/desktop": frozenset({_SHELL, _TS_CLIENT}),
    "src/mobile": frozenset({_SHELL, _TS_CLIENT}),
}

# How a TypeScript package names another: by its name, or by the alias every
# package that uses core has for it (`#/core/*` in their tsconfig).
_TS_ALIASES: Final[dict[str, str]] = {
    "@jupiter/webapi-client": _TS_CLIENT,
    "@jupiter/core": _TS_CORE,
    "#/core": _TS_CORE,
    "@jupiter/shell": _SHELL,
}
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


def _tracked(*patterns: str) -> list[str]:
    """The files git keeps that match the patterns."""
    return subprocess.run(
        ["git", "ls-files", "--", *patterns],
        cwd=_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()


def _package_of(path: str, packages: dict[str, frozenset[str]]) -> str | None:
    """The package a file of the repository is in, if it is in one."""
    if packages is _PYTHON:
        for folder, package in _RUN_BY.items():
            if path.startswith(f"{folder}/"):
                return package
    owners = [package for package in packages if path.startswith(f"{package}/")]
    return max(owners, key=len) if owners else None


def _python_packages() -> list[str]:
    """Every Python package of the repository, by its folder."""
    return sorted(
        Path(path).parent.as_posix()
        for path in _tracked("*pyproject.toml")
        if Path(path).parent.as_posix() != "."
    )


@functools.cache
def _python_modules() -> dict[str, str]:
    """The package of every module the Python packages define, by its name."""
    modules = {}
    for path in _tracked("*.py"):
        package = _package_of(path, _PYTHON)
        if package is None:
            continue
        if any(path.startswith(f"{folder}/") for folder in _RUN_BY):
            continue
        parts = list(Path(path).relative_to(package).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        # A test file (`x.test.py`) is no module anyone imports.
        if parts and all(part.isidentifier() for part in parts):
            modules[".".join(parts)] = package
    return modules


@functools.cache
def _python_imports() -> tuple[tuple[str, str, int, str], ...]:
    """Each import of a module of ours: the file, its package, the line, the module."""
    return tuple(_find_python_imports())


def _find_python_imports() -> Iterator[tuple[str, str, int, str]]:
    modules = _python_modules()
    for path in _tracked("*.py"):
        package = _package_of(path, _PYTHON)
        if package is None:
            continue
        for node in ast.walk(ast.parse((_ROOT / path).read_text(), path)):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                parts = name.split(".")
                for end in range(len(parts), 0, -1):
                    if ".".join(parts[:end]) in modules:
                        yield path, package, node.lineno, name
                        break


def _python_package_of_module(name: str) -> str:
    modules = _python_modules()
    parts = name.split(".")
    return next(
        modules[".".join(parts[:end])]
        for end in range(len(parts), 0, -1)
        if ".".join(parts[:end]) in modules
    )


@functools.cache
def _ts_imports() -> tuple[tuple[str, str, str, str], ...]:
    """Each import of another package of ours: the file, its package, what it names, that package."""
    return tuple(_find_ts_imports())


def _find_ts_imports() -> Iterator[tuple[str, str, str, str]]:
    for path in _tracked(*(f"*{suffix}" for suffix in _TS_SUFFIXES)):
        package = _package_of(path, _TS)
        if package is None:
            continue
        for spec in _TS_IMPORT.findall((_ROOT / path).read_text()):
            if spec.startswith("."):
                target = (_ROOT / path).parent.joinpath(spec).resolve()
                other = _package_of(target.relative_to(_ROOT).as_posix(), _TS)
            else:
                other = next(
                    (
                        to
                        for alias, to in _TS_ALIASES.items()
                        if spec == alias or spec.startswith(f"{alias}/")
                    ),
                    None,
                )
            if other is not None and other != package:
                yield path, package, spec, other


def _declared(package: str) -> set[str]:
    """The packages of ours a Python package says it depends on, by their folders."""
    by_name = {
        tomllib.loads((_ROOT / folder / "pyproject.toml").read_text())["project"][
            "name"
        ].replace("_", "-"): folder
        for folder in _PYTHON
    }
    project = tomllib.loads((_ROOT / package / "pyproject.toml").read_text())["project"]
    names = (
        re.split(r"[\s<>=~!;\[]", dependency)[0]
        for dependency in project["dependencies"]
    )
    return {
        by_name[name.replace("_", "-")]
        for name in names
        if name.replace("_", "-") in by_name
    }


def test_every_python_package_is_placed() -> None:
    """A new package says what it may import, and a gone one leaves the list."""
    assert sorted(_PYTHON) == _python_packages(), "place each package in _PYTHON"


def test_every_ts_package_is_placed() -> None:
    """A new package says what it may import, and a gone one leaves the list."""
    packages = sorted(
        Path(path).parent.as_posix() for path in _tracked("*package.json")
    )
    assert sorted(_TS) == [
        package for package in packages if package != "."
    ], "place each package in _TS"


def test_finds_the_imports() -> None:
    """A check that finds nothing checks nothing."""
    assert len(_python_imports()) > 5000
    assert len(_ts_imports()) > 3000


@pytest.mark.parametrize("package", sorted(_PYTHON))
def test_a_python_package_imports_only_what_is_below_it(package: str) -> None:
    """Fails with each import of a package this one may not use."""
    wrong = [
        f"{path}:{line} {name}"
        for path, of, line, name in _python_imports()
        if of == package
        and (other := _python_package_of_module(name)) != package
        and other not in _PYTHON[package]
    ]
    assert wrong == [], f"{package} may import only {sorted(_PYTHON[package])}: {wrong}"


@pytest.mark.parametrize("package", sorted(_PYTHON))
def test_a_python_package_declares_what_it_imports(package: str) -> None:
    """uv installs a package's dependencies from its pyproject, not from its imports."""
    used = {
        _python_package_of_module(name)
        for _, of, _, name in _python_imports()
        if of == package
    } - {package}
    missing = used - _declared(package)
    assert not missing, f"{package}/pyproject.toml does not depend on {sorted(missing)}"


@pytest.mark.parametrize("program", sorted(_CORE_FOR_WEBAPI_CLIENTS))
def test_the_webapis_clients_take_from_core_only_config_and_telemetry(
    program: str,
) -> None:
    """The API, the MCP server and the webhooks do the work through the WebAPI (ADR 0004)."""
    allowed = _CORE_FOR_WEBAPI_CLIENTS[program]
    wrong = [
        f"{path}:{line} {name}"
        for path, of, line, name in _python_imports()
        if of == program
        and _python_package_of_module(name) == _CORE
        and not any(name == ok or name.startswith(f"{ok}.") for ok in allowed)
    ]
    assert wrong == [], f"{program} goes to the WebAPI for this: {wrong}"


@pytest.mark.parametrize("package", sorted(_TS))
def test_a_ts_package_imports_only_what_is_below_it(package: str) -> None:
    """Fails with each import of a package this one may not use."""
    wrong = [
        f"{path} {spec}"
        for path, of, spec, other in _ts_imports()
        if of == package and other not in _TS[package]
    ]
    assert wrong == [], f"{package} may import only {sorted(_TS[package])}: {wrong}"


def test_the_ts_packages_are_named_as_the_aliases_say() -> None:
    """The aliases point at the packages that have those names."""
    for alias, folder in _TS_ALIASES.items():
        if alias.startswith("@"):
            assert (
                json.loads((_ROOT / folder / "package.json").read_text())["name"]
                == alias
            )
