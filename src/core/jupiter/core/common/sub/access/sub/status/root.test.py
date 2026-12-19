"""Tests for the access a user has to an entity, however they got it."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import AccessStatus
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_TODO = EntityLink.std(NamedEntityTag.TODO_TASK.value, EntityId("4"))


def _a_status(entity: EntityLink = _TODO) -> AccessStatus:
    return AccessStatus.new_access_status(
        make_domain_context(),
        EntityId("1"),
        entity,
        EntityId("9"),
        AccessLevel.READER,
        AccessStatusReason.GRANT,
        EntityId("5"),
    )


def test_a_new_status_records_a_level_and_where_it_comes_from() -> None:
    """The grant it is due to, and whether it is inherited."""
    status = _a_status()

    assert status.access_domain.ref_id == EntityId("1")
    assert status.entity == _TODO
    assert status.user_ref_id == EntityId("9")
    assert status.access_level == AccessLevel.READER
    assert status.reason == AccessStatusReason.GRANT
    assert status.access_grant_ref_id == EntityId("5")


def test_a_status_is_keyed_by_domain_entity_and_user() -> None:
    """One per user and entity."""
    assert _a_status().raw_key == (EntityId("1"), _TODO, EntityId("9"))


def test_a_status_is_on_an_entity_not_on_one_of_its_parts() -> None:
    """The link must be a standard one."""
    with pytest.raises(InputValidationError, match="'std'"):
        _a_status(EntityLink(the_type="TodoTask", ref_id=EntityId("4"), purpose="note"))


def test_a_status_is_updated() -> None:
    """Each part or none of them."""
    status = _a_status()
    ctx = make_domain_context()

    changed = status.update(
        ctx,
        access_level=UpdateAction.change_to(AccessLevel.WRITER),
        reason=UpdateAction.change_to(AccessStatusReason.INHERITED),
        access_grant_ref_id=UpdateAction.change_to(EntityId("6")),
    )
    kept = status.update(
        ctx,
        access_level=UpdateAction.do_nothing(),
        reason=UpdateAction.do_nothing(),
        access_grant_ref_id=UpdateAction.do_nothing(),
    )

    assert (changed.access_level, changed.reason, changed.access_grant_ref_id) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
        EntityId("6"),
    )
    assert (kept.access_level, kept.reason, kept.access_grant_ref_id) == (
        AccessLevel.READER,
        AccessStatusReason.GRANT,
        EntityId("5"),
    )
