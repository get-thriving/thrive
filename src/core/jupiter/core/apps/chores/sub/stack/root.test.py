"""Tests for a chore stack."""

from jupiter.core.apps.chores.sub.stack.name import ChoreStackName
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction


def _a_stack() -> ChoreStack:
    return ChoreStack.new_chore_stack(
        make_domain_context(),
        chore_collection_ref_id=EntityId("1"),
        name=ChoreStackName("Saturday cleaning"),
        period=RecurringTaskPeriod.WEEKLY,
        aspect_ref_id=EntityId("2"),
        chapter_ref_id=None,
        goal_ref_id=None,
    )


def test_a_new_stack_is_in_its_collection() -> None:
    """With what it was made with."""
    stack = _a_stack()

    assert stack.chore_collection.ref_id == EntityId("1")
    assert stack.name == ChoreStackName("Saturday cleaning")
    assert stack.period == RecurringTaskPeriod.WEEKLY
    assert stack.aspect_ref_id == EntityId("2")
    assert stack.chapter_ref_id is None
    assert stack.goal_ref_id is None
    assert not stack.archived


def test_an_update_changes_only_what_is_asked() -> None:
    """And the period stays as it was made."""
    stack = _a_stack()

    updated = stack.update(
        make_domain_context(at=DEFAULT_TEST_TIME.add_minutes(5)),
        name=UpdateAction.change_to(ChoreStackName("Sunday cleaning")),
        aspect_ref_id=UpdateAction.do_nothing(),
        chapter_ref_id=UpdateAction.change_to(EntityId("4")),
        goal_ref_id=UpdateAction.do_nothing(),
    )

    assert updated.name == ChoreStackName("Sunday cleaning")
    assert updated.aspect_ref_id == EntityId("2")
    assert updated.chapter_ref_id == EntityId("4")
    assert updated.goal_ref_id is None
    assert updated.period == RecurringTaskPeriod.WEEKLY
    assert updated.version == stack.version + 1
