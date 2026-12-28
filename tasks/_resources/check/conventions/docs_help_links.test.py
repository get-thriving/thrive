"""Every help link of the apps opens a page of the docs.

The `DocsHelp` button of a screen links to the docs page about it, by a path
that is written by hand. The docs are built with directory URLs, so the path
`concepts/habits` is the page `concepts/habits.md`. A path with no page behind
it is a link to nowhere.

A link in the text of a screen (`DocsPageLink`) names its page the same way.
"""

import re
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_DOCS_HELP: Final[Path] = _ROOT / "src/core/jupiter/core/infra/component/docs-help.tsx"
_DOCS: Final[Path] = _ROOT / "src/docs/material"
_SCREENS: Final[tuple[Path, ...]] = (
    _ROOT / "src/core/jupiter/core",
    _ROOT / "src/webui/app",
    _ROOT / "src/published/app",
)
_PAGE_LINK: Final[re.Pattern[str]] = re.compile(r'<DocsPageLink\s+page="([^"]*)"')
_RETURN: Final[re.Pattern[str]] = re.compile(r'^\s+return "([^"]*)";$', re.MULTILINE)


def _help_paths() -> list[str]:
    """The paths of the docs `subjectToUrl` gives, but for the docs' root."""
    source = _DOCS_HELP.read_text()
    body = source[source.index("function subjectToUrl(") :]
    return [path for path in _RETURN.findall(body) if path != ""]


def _page_link_paths() -> list[str]:
    """The paths of the docs the links in the text of the screens give."""
    return [
        path
        for screens in _SCREENS
        for source in sorted(screens.rglob("*.tsx"))
        if not source.name.endswith(".test.tsx")
        for path in _PAGE_LINK.findall(source.read_text())
    ]


def _has_page(path: str) -> bool:
    return (_DOCS / f"{path}.md").exists() or (_DOCS / path / "index.md").exists()


def test_finds_the_help_links() -> None:
    """A check that finds nothing checks nothing."""
    assert len(_help_paths()) > 25
    assert len(_page_link_paths()) > 0


def test_each_help_link_opens_a_page() -> None:
    """Fails with the paths that have no page."""
    missing = [
        path for path in [*_help_paths(), *_page_link_paths()] if not _has_page(path)
    ]

    assert missing == []
