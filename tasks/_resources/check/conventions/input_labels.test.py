"""Every form label is tied to the box it names.

A Material UI `InputLabel` draws the label over its box, but it is a plain
`<label>`: a screen reader, a click on the label and a test that finds a box by
its label (`getByLabelText`) only know which box it names when the two are
tied. So each `InputLabel` either points at the box's id with `htmlFor`, or has
an id of its own that the box (a `Select`, or a picker that passes it on) names
as its `labelId` or `aria-labelledby`.
"""

import re
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_SOURCES: Final[list[Path]] = [
    _ROOT / "src/core/jupiter",
    _ROOT / "src/webui/app",
    _ROOT / "src/published/app",
]
_LABEL: Final[re.Pattern[str]] = re.compile(r"<InputLabel\b")
_TIED_BY: Final[re.Pattern[str]] = re.compile(r"\b(?:labelId|aria-labelledby)=")


def _tag(source: str, start: int) -> str:
    """The JSX tag that starts at `start`, up to the `>` that closes it."""
    depth = 0
    quote = ""
    for index in range(start, len(source)):
        char = source[index]
        if quote:
            if char == quote:
                quote = ""
        elif char == '"' or (char in "'`" and depth > 0):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif char == ">" and depth == 0:
            return source[start : index + 1]
    raise ValueError(f"An unclosed tag at {start}")


def _attribute(tag: str, name: str) -> str | None:
    """The text of an attribute's value: a string's contents or an expression's."""
    found = re.search(rf"\s{name}=", tag)
    if found is None:
        return None
    start = found.end()
    if tag[start] == '"':
        return tag[start + 1 : tag.index('"', start + 1)]
    depth = 0
    for index in range(start, len(tag)):
        if tag[index] == "{":
            depth += 1
        elif tag[index] == "}":
            depth -= 1
            if depth == 0:
                return tag[start + 1 : index]
    return None


def _tied_ids(source: str) -> list[str]:
    """The values of each labelId and aria-labelledby in a file."""
    return [
        value
        for found in _TIED_BY.finditer(source)
        if (value := _attribute(source[found.start() - 1 :], found.group()[:-1]))
        is not None
    ]


def _untied_labels() -> list[str]:
    untied = []
    for root in _SOURCES:
        for path in sorted(root.rglob("*.tsx")):
            if path.name.endswith(".test.tsx"):
                continue
            source = path.read_text()
            tied_ids = _tied_ids(source)
            for found in _LABEL.finditer(source):
                tag = _tag(source, found.start())
                if _attribute(tag, "htmlFor") is not None:
                    continue
                label_id = _attribute(tag, "id")
                if label_id is not None and any(label_id in v for v in tied_ids):
                    continue
                line = source.count("\n", 0, found.start()) + 1
                untied.append(f"{path.relative_to(_ROOT)}:{line}")
    return untied


def _labels() -> int:
    return sum(
        len(_LABEL.findall(path.read_text()))
        for root in _SOURCES
        for path in root.rglob("*.tsx")
        if not path.name.endswith(".test.tsx")
    )


def test_finds_the_labels() -> None:
    """A check that finds nothing checks nothing."""
    # Well below the count (229 when this was last set, after the inline
    # editors of ADR 0029 replaced many forms), so that a form that
    # moves into a component shared by several pages does not trip it.
    assert _labels() > 180


def test_each_label_is_tied_to_its_box() -> None:
    """Fails with the labels that name no box."""
    assert _untied_labels() == []
