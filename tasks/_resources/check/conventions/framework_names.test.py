"""The framework names nothing of Thrive's.

The framework could serve any project, and it does not depend on core in its
ideas any more than in its imports (AGENTS.md, "Framework and core"). What
only core knows reaches it through an extension that core fills in. So no
name, string or comment of the framework, its tests included, names Thrive,
one of its concepts or one of its third parties. Webhooks, the WebAPI and MCP
app forms, and Sentry are the framework's own: it offers them to any project.
"""

import io
import re
import subprocess
import tokenize
from collections.abc import Iterator
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_FRAMEWORK: Final[str] = "src/alib/py/framework"
_THRIVES: Final[re.Pattern[str]] = re.compile(
    r"\b(thrive|get-thriving|universes?|workspaces?|stripe|algolia|resend)\b"
    r"|jupiter[._]core\b",
    re.IGNORECASE,
)


def _words() -> Iterator[tuple[str, int, str]]:
    """Each name, string and comment of the framework: the file, the line, the text."""
    paths = subprocess.run(
        ["git", "ls-files", "--", f"{_FRAMEWORK}/*.py"],
        cwd=_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    for path in paths:
        source = io.StringIO((_ROOT / path).read_text())
        for token in tokenize.generate_tokens(source.readline):
            if token.type == tokenize.NAME:
                # `workspace_id` names a workspace as much as `workspace` does.
                yield path, token.start[0], token.string.replace("_", " ")
            elif token.type in (tokenize.STRING, tokenize.COMMENT):
                yield path, token.start[0], token.string


def test_finds_the_framework() -> None:
    """A check that finds nothing checks nothing."""
    assert sum(1 for _ in _words()) > 50000


def test_names_nothing_of_thrives() -> None:
    """Fails with each place that names Thrive, its concepts or its third parties."""
    wrong = [
        f"{path}:{line} {match.group(0)}"
        for path, line, text in _words()
        for match in _THRIVES.finditer(text)
    ]
    assert wrong == [], f"the framework is no place for these: {wrong}"
