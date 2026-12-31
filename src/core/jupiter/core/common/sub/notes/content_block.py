"""A particular block of content in a note."""

import abc
from typing import Literal, assert_never

from jupiter.core.common.url import URL
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmDecodingError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import (
    AtomicValue,
    CompositeValue,
    hashable_value,
    value,
)


@hashable_value
class CorrelationId(AtomicValue[str]):
    """A generic entity id."""

    the_id: str


class CorrelationIdDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[CorrelationId]):
    """Encode to a database primitive."""

    def to_primitive(self, value: CorrelationId) -> str:
        """Encode to a database primitive."""
        return value.the_id


class CorrelationIdDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[CorrelationId]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> CorrelationId:
        """Decode from a raw string."""
        correlation_id: str = primitive.strip()

        if len(correlation_id) == 0:
            raise RealmDecodingError("Expected correlation id to be non-empty")

        return CorrelationId(correlation_id)


@value
class NoteContentBlock(CompositeValue, abc.ABC):
    """A particular block of content in a note."""

    correlation_id: CorrelationId


@value
class ParagraphBlock(NoteContentBlock):
    """A paragraph of text."""

    kind: Literal["paragraph"]
    correlation_id: CorrelationId
    text: str


@value
class HeadingBlock(NoteContentBlock):
    """A heading."""

    kind: Literal["heading"]
    correlation_id: CorrelationId
    text: str
    level: int


@value
class ListItem(CompositeValue):
    """A list item."""

    text: str
    items: list["ListItem"]


@value
class BulletedListBlock(NoteContentBlock):
    """A bulleted list."""

    kind: Literal["bulleted-list"]
    correlation_id: CorrelationId
    items: list[ListItem]


@value
class NumberedListBlock(NoteContentBlock):
    """A numbered list."""

    kind: Literal["numbered-list"]
    correlation_id: CorrelationId
    items: list[ListItem]


@value
class ChecklistItem(CompositeValue):
    """A checklist item."""

    text: str
    checked: bool


@value
class ChecklistBlock(NoteContentBlock):
    """A todo list."""

    kind: Literal["checklist"]
    correlation_id: CorrelationId
    items: list[ChecklistItem]


@value
class TableBlock(NoteContentBlock):
    """A table."""

    kind: Literal["table"]
    with_header: bool
    contents: list[list[str]]


@value
class CodeBlock(NoteContentBlock):
    """A code block."""

    kind: Literal["code"]
    correlation_id: CorrelationId
    code: str
    language: str | None
    show_line_numbers: bool | None


@value
class QuoteBlock(NoteContentBlock):
    """A quote."""

    kind: Literal["quote"]
    correlation_id: CorrelationId
    text: str


@value
class DividerBlock(NoteContentBlock):
    """A divider."""

    kind: Literal["divider"]
    correlation_id: CorrelationId


@value
class LinkBlock(NoteContentBlock):
    """A link."""

    kind: Literal["link"]
    correlation_id: CorrelationId
    url: URL


@value
class EntityReferenceBlock(NoteContentBlock):
    """A link."""

    kind: Literal["entity-reference"]
    correlation_id: CorrelationId
    entity_tag: NamedEntityTag
    ref_id: EntityId


OneOfNoteContentBlock = (
    ParagraphBlock
    | HeadingBlock
    | BulletedListBlock
    | NumberedListBlock
    | ChecklistBlock
    | TableBlock
    | CodeBlock
    | QuoteBlock
    | DividerBlock
    | LinkBlock
    | EntityReferenceBlock
)


def _flatten_list_item(item: ListItem) -> str:
    parts: list[str] = []
    t = item.text.strip()
    if t:
        parts.append(t)
    for sub in item.items:
        s = _flatten_list_item(sub).strip()
        if s:
            parts.append(s)
    return " ".join(parts)


def _flatten_one_block(block: OneOfNoteContentBlock) -> str:
    match block:
        case ParagraphBlock():
            return block.text
        case HeadingBlock():
            return block.text
        case BulletedListBlock() | NumberedListBlock():
            pieces = [
                s for item in block.items if (s := _flatten_list_item(item).strip())
            ]
            return " ".join(pieces)
        case ChecklistBlock():
            return " ".join(
                item.text.strip() for item in block.items if item.text.strip()
            )
        case TableBlock():
            return "\n".join(
                " ".join(cell.strip() for cell in row if cell.strip())
                for row in block.contents
            )
        case CodeBlock():
            return block.code
        case QuoteBlock():
            return block.text
        case DividerBlock():
            return ""
        case LinkBlock():
            return str(block.url)
        case EntityReferenceBlock():
            return f"{block.entity_tag.value} {block.ref_id}"
        case _:
            assert_never(block)


def flatten_note_contents(blocks: list[OneOfNoteContentBlock]) -> str:
    """Concatenate human-readable text from note blocks (e.g. for full-text search indexing)."""
    segments: list[str] = []
    for block in blocks:
        s = _flatten_one_block(block).strip()
        if s:
            segments.append(s)
    return "\n".join(segments)
