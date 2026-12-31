"""Tests for the summary about an entity."""

import dataclasses

from jupiter.core.apps.chores.testing.builders import new_chore
from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName


def test_sums_up_an_entity_under_its_own_tag() -> None:
    """The tag is the entity's class, the rest is copied from it."""
    chore = new_chore().assign_ref_id(EntityId("7"))

    summary = EntitySummary.from_entity(chore)

    assert summary.entity_tag is NamedEntityTag.CHORE
    assert summary.parent_ref_id == chore.parent_ref_id
    assert summary.ref_id == EntityId("7")
    assert summary.name == chore.name
    assert summary.archived is False
    assert summary.created_time == chore.created_time
    assert summary.last_modified_time == chore.last_modified_time
    assert summary.archived_time is None


def test_sums_up_an_inbox_task_as_other() -> None:
    """Inbox tasks have no tag of their own."""
    chore = new_chore().assign_ref_id(EntityId("7"))

    summary = EntitySummary.from_inbox_task(chore)

    assert summary.entity_tag is NamedEntityTag.OTHER
    assert summary.ref_id == EntityId("7")


def test_goes_to_the_database_and_back() -> None:
    """Every field comes back, the name as a plain entity name."""
    chore = new_chore().assign_ref_id(EntityId("7"))
    summary = EntitySummary.from_entity(chore)

    read_back = stored_and_read_back(summary)

    assert read_back == dataclasses.replace(summary, name=EntityName(str(chore.name)))
