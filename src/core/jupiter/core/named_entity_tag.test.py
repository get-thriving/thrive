"""Tests for the tags of the known entities."""

import pytest
from jupiter.core.apps.chores.testing.builders import new_chore
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.entity import AboveGroundEntity, Entity
from jupiter.framework.realm.realm import DatabaseRealm


def _entities_by_name() -> dict[str, type[Entity]]:
    return {
        entity_type.__name__: entity_type
        for entity_type in realm_codec_registry().get_all_registered_types(
            Entity, DatabaseRealm
        )
    }


@pytest.mark.parametrize(
    "tag", [tag for tag in NamedEntityTag if tag is not NamedEntityTag.OTHER]
)
def test_each_tag_names_an_entity_above_ground(tag: NamedEntityTag) -> None:
    """A tag is the name of an entity's class, so it cannot drift from it."""
    entity_type = _entities_by_name().get(tag.value)

    assert entity_type is not None, f"No entity is called {tag.value}"
    assert issubclass(entity_type, AboveGroundEntity)


def test_an_entity_is_tagged_by_its_class() -> None:
    """A chore is a chore."""
    assert NamedEntityTag.from_entity(new_chore()) is NamedEntityTag.CHORE


def test_an_inbox_task_is_tagged_other() -> None:
    """Inbox tasks have no tag of their own."""
    assert NamedEntityTag.from_inbox_task() is NamedEntityTag.OTHER


@pytest.mark.parametrize(
    ("entity_type", "is_valid"),
    [("Chore", True), ("Other", True), ("chore", False), ("InboxTask", False)],
)
def test_knows_which_names_are_tags(entity_type: str, is_valid: bool) -> None:
    """By the exact name of the class."""
    assert NamedEntityTag.is_valid(entity_type) is is_valid


def test_shows_as_its_value() -> None:
    """The class name."""
    assert str(NamedEntityTag.BIG_PLAN) == "BigPlan"
