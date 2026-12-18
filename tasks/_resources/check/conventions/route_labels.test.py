"""Every route that is a column says what it is called (ADR 0020, ADR 0021).

A column of the columns is a crumb of the breadcrumb and the title of the
phone, and there is no falling back on the path for its name. So the `handle`
of every route must have a `label`. The two routes of the roots, which are not
columns, are the only ones with a level and no label.
"""

import re
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
# The apps' own routes, and those of the web UI.
_ROUTE_ROOTS: Final[tuple[Path, ...]] = (
    _ROOT / "src/core/jupiter/core/apps",
    _ROOT / "src/webui/app/routes",
)
_HANDLE_START: Final[str] = "export const handle = {\n"
_LABEL: Final[re.Pattern[str]] = re.compile(r"^ {2}label:", re.MULTILINE)


def _handle_of(source: str) -> str | None:
    """The text of the `export const handle = { ... };` of a route, if any."""
    start = source.find(_HANDLE_START)
    if start == -1:
        return None
    end = source.find("\n};", start)
    return None if end == -1 else source[start:end]


def _handles() -> dict[str, str]:
    """The handle of every route that has one, by its path in the repository."""
    handles = {}
    for root in _ROUTE_ROOTS:
        for path in sorted(root.rglob("*.tsx")):
            if "node_modules" in path.parts:
                continue
            handle = _handle_of(path.read_text())
            if handle is not None:
                handles[path.relative_to(_ROOT).as_posix()] = handle
    return handles


def test_finds_the_routes() -> None:
    """A check that finds nothing checks nothing."""
    assert len(_handles()) > 150


def test_gives_each_column_route_a_label() -> None:
    """Fails with the routes that have no label and are not a root."""
    missing = [
        path
        for path, handle in _handles().items()
        if "DisplayType.ROOT" not in handle and not _LABEL.search(handle)
    ]

    assert missing == []
