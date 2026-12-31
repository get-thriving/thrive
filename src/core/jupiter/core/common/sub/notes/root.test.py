"""Tests for a note on an entity."""

import pytest
from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES, Note
from jupiter.core.common.sub.notes.testing.builders import paragraph
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_CHORE = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("5"))


def _note(owner: EntityLink = _CHORE) -> Note:
    return Note.new_note(make_domain_context(), EntityId("2"), owner, [paragraph("Hi")])


def test_a_new_note_is_named_after_its_owner() -> None:
    """It has no name of its own."""
    note = _note()

    assert note.name == EntityName("Chore with id #5")
    assert note.owner == _CHORE
    assert note.content == [paragraph("Hi")]
    assert note.flatten_contents() == "Hi"


def test_only_some_entities_can_have_notes() -> None:
    """Those a note makes sense for."""
    with pytest.raises(InputValidationError, match="Invalid note owner"):
        _note(EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("5")))


def test_the_entities_that_can_have_notes_are_tags() -> None:
    """Each is the name of an entity."""
    assert all(NamedEntityTag.is_valid(owner) for owner in ALLOWED_NOTE_OWNER_TYPES)


def test_the_owner_must_be_a_standard_link() -> None:
    """Not a link for some other purpose."""
    with pytest.raises(InputValidationError, match="purpose must be 'std'"):
        _note(EntityLink(NamedEntityTag.CHORE.value, EntityId("5"), "other"))


def test_the_content_can_be_changed() -> None:
    """Or kept."""
    note = _note()

    changed = note.update(
        make_domain_context(), UpdateAction.change_to([paragraph("Bye")])
    )
    kept = changed.update(make_domain_context(), UpdateAction.do_nothing())

    assert changed.content == [paragraph("Bye")]
    assert kept.content == [paragraph("Bye")]


@pytest.mark.parametrize(
    ("owner_type", "independent"),
    [
        (NamedEntityTag.WORKING_MEM, False),
        (NamedEntityTag.DOC, False),
        (NamedEntityTag.JOURNAL, False),
        (NamedEntityTag.CHORE, True),
        (NamedEntityTag.TODO_TASK, True),
    ],
)
def test_some_notes_are_their_owners_body(
    owner_type: NamedEntityTag, independent: bool
) -> None:
    """A doc's or a journal's note is the doc, and goes only with it."""
    note = _note(EntityLink.std(owner_type.value, EntityId("5")))

    assert note.can_be_removed_independently is independent
