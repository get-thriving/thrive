"""Tests for publish entity."""

import pytest
from jupiter.core.common.sub.publish.sub.entity.root import (
    ALLOWED_PUBLISH_OWNER_TYPES,
    DEFAULT_PUBLISH_ENTITY_NAME,
    EntityIsAlreadyActiveError,
    EntityIsAlreadyDraftError,
    PublishEntity,
)
from jupiter.core.common.sub.publish.sub.entity.status import PublishEntityStatus
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


def test_allowed_publish_owner_types_matches_shareable_named_entity_tags() -> None:
    """The entities with a public page."""
    assert ALLOWED_PUBLISH_OWNER_TYPES == frozenset(
        {
            NamedEntityTag.TODO_TASK.value,
            NamedEntityTag.TIME_PLAN.value,
            NamedEntityTag.SCHEDULE_STREAM.value,
            NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value,
            NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value,
            NamedEntityTag.HABIT.value,
            NamedEntityTag.HABIT_STACK.value,
            NamedEntityTag.CHORE.value,
            NamedEntityTag.CHORE_STACK.value,
            NamedEntityTag.BIG_PLAN.value,
            NamedEntityTag.DOC.value,
            NamedEntityTag.DIR.value,
            NamedEntityTag.JOURNAL.value,
            NamedEntityTag.VACATION.value,
            NamedEntityTag.SMART_LIST.value,
            NamedEntityTag.SMART_LIST_ITEM.value,
            NamedEntityTag.METRIC.value,
            NamedEntityTag.METRIC_ENTRY.value,
            NamedEntityTag.PERSON.value,
        }
    )


_CHORE = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("5"))


def _entity(owner: EntityLink = _CHORE) -> PublishEntity:
    return PublishEntity.new_publish_entity(make_domain_context(), EntityId("2"), owner)


def test_a_new_publish_entity_is_a_draft_with_a_fresh_external_id() -> None:
    """Nothing is public until it is activated."""
    first = _entity()
    second = _entity()

    assert first.owner == _CHORE
    assert first.status is PublishEntityStatus.DRAFT
    assert first.name == DEFAULT_PUBLISH_ENTITY_NAME
    assert first.external_id != second.external_id


def test_only_some_entities_can_be_published() -> None:
    """Those with a public page."""
    with pytest.raises(InputValidationError, match="Invalid publish entity owner"):
        _entity(EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("5")))


def test_the_owner_must_be_a_standard_link() -> None:
    """Not a link for some other purpose."""
    with pytest.raises(InputValidationError, match="purpose must be 'std'"):
        _entity(EntityLink(NamedEntityTag.CHORE.value, EntityId("5"), "other"))


def test_an_entity_goes_from_draft_to_active_and_back() -> None:
    """But not to the status it is already in."""
    draft = _entity()

    active = draft.activate(make_domain_context())
    assert active.status is PublishEntityStatus.ACTIVE
    with pytest.raises(EntityIsAlreadyActiveError):
        active.activate(make_domain_context())

    back = active.to_draft(make_domain_context())
    assert back.status is PublishEntityStatus.DRAFT
    with pytest.raises(EntityIsAlreadyDraftError):
        back.to_draft(make_domain_context())
