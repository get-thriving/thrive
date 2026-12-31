"""Tests for the blocks of content in a note."""

import pytest
from jupiter.core.common.sub.notes.content_block import (
    BulletedListBlock,
    ChecklistBlock,
    ChecklistItem,
    CodeBlock,
    CorrelationId,
    DividerBlock,
    EntityReferenceBlock,
    HeadingBlock,
    LinkBlock,
    ListItem,
    NumberedListBlock,
    OneOfNoteContentBlock,
    ParagraphBlock,
    QuoteBlock,
    TableBlock,
    flatten_note_contents,
)
from jupiter.core.common.url import URL
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmDecodingError

_ID = CorrelationId("c1")
_NESTED = [
    ListItem(text="Fruit", items=[ListItem(text=" apples ", items=[])]),
    ListItem(text="  ", items=[ListItem(text="pears", items=[])]),
    ListItem(text="Empty", items=[ListItem(text=" ", items=[])]),
]

_BLOCKS: list[tuple[OneOfNoteContentBlock, str]] = [
    (ParagraphBlock(kind="paragraph", correlation_id=_ID, text="Hello"), "Hello"),
    (HeadingBlock(kind="heading", correlation_id=_ID, text="Title", level=2), "Title"),
    (
        BulletedListBlock(kind="bulleted-list", correlation_id=_ID, items=_NESTED),
        "Fruit apples pears Empty",
    ),
    (
        NumberedListBlock(kind="numbered-list", correlation_id=_ID, items=_NESTED),
        "Fruit apples pears Empty",
    ),
    (
        ChecklistBlock(
            kind="checklist",
            correlation_id=_ID,
            items=[
                ChecklistItem(text="milk", checked=True),
                ChecklistItem(text=" ", checked=False),
                ChecklistItem(text="eggs ", checked=False),
            ],
        ),
        "milk eggs",
    ),
    (
        TableBlock(
            kind="table",
            correlation_id=_ID,
            with_header=True,
            contents=[["a", " b "], ["", "c"]],
        ),
        "a b\nc",
    ),
    (
        CodeBlock(
            kind="code",
            correlation_id=_ID,
            code="print(1)",
            language="python",
            show_line_numbers=None,
        ),
        "print(1)",
    ),
    (QuoteBlock(kind="quote", correlation_id=_ID, text="To be"), "To be"),
    (DividerBlock(kind="divider", correlation_id=_ID), ""),
    (
        LinkBlock(kind="link", correlation_id=_ID, url=URL("https://example.com")),
        "https://example.com",
    ),
    (
        EntityReferenceBlock(
            kind="entity-reference",
            correlation_id=_ID,
            entity_tag=NamedEntityTag.CHORE,
            ref_id=EntityId("7"),
        ),
        "Chore 7",
    ),
]


@pytest.mark.parametrize(
    ("block", "text"), _BLOCKS, ids=lambda b: getattr(b, "kind", "")
)
def test_a_block_flattens_to_its_words(block: OneOfNoteContentBlock, text: str) -> None:
    """Without the blanks, for search to index."""
    assert flatten_note_contents([block]) == text


@pytest.mark.parametrize(
    ("block", "text"), _BLOCKS, ids=lambda b: getattr(b, "kind", "")
)
def test_a_block_goes_to_the_database_and_back(
    block: OneOfNoteContentBlock, text: str
) -> None:
    """As it was."""
    assert stored_and_read_back(block) == block


def test_the_blocks_of_a_note_flatten_one_to_a_line() -> None:
    """Leaving out the blocks with no words."""
    blocks = [block for block, _ in _BLOCKS[:2]] + [_BLOCKS[8][0], _BLOCKS[7][0]]

    assert flatten_note_contents(blocks) == "Hello\nTitle\nTo be"
    assert flatten_note_contents([]) == ""


def test_a_correlation_id_is_read_without_the_spaces_around_it() -> None:
    """And is never empty."""
    assert read(CorrelationId, " c1 ") == CorrelationId("c1")
    with pytest.raises(RealmDecodingError, match="non-empty"):
        read(CorrelationId, "  ")
