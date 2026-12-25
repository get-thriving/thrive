"""Tests for an entry of the task generation log."""

import pytest
from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_todo_task,
)
from jupiter.core.gen.log_entry import GenLogEntry
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp


def _entry() -> GenLogEntry:
    return GenLogEntry.new_log_entry(
        make_domain_context(),
        gen_log_ref_id=EntityId("2"),
        gen_even_if_not_modified=True,
        today=ADate.from_str("2026-06-15"),
        gen_targets=[SyncTarget.HABITS, SyncTarget.CHORES],
        period=[RecurringTaskPeriod.WEEKLY],
        filter_aspect_ref_ids=None,
        filter_habit_ref_ids=[EntityId("8")],
        filter_chore_ref_ids=None,
        filter_metric_ref_ids=None,
        filter_person_ref_ids=None,
        filter_slack_task_ref_ids=None,
        filter_email_task_ref_ids=None,
    )


def test_a_new_entry_is_open_and_empty() -> None:
    """With what it was asked to do."""
    entry = _entry()

    assert entry.opened
    assert entry.gen_even_if_not_modified
    assert entry.period == [RecurringTaskPeriod.WEEKLY]
    assert entry.filter_habit_ref_ids == [EntityId("8")]
    assert entry.entity_created_records == []
    assert entry.entity_updated_records == []
    assert entry.entity_removed_records == []
    assert str(entry.name).startswith("Task Generation Log Entry for habits,chores at ")


def test_the_name_says_the_targets_and_the_time() -> None:
    """In that order."""
    at = Timestamp.from_components(2026, 6, 15, 9, 0)

    name = GenLogEntry.build_name([SyncTarget.JOURNALS], at)

    assert str(name) == f"Task Generation Log Entry for journals at {at}"


async def test_an_open_entry_records_what_was_made_changed_and_removed(
    world: World,
) -> None:
    """Each in its own list; inbox tasks with their own tag."""
    inbox_task = await a_todo_task(world)
    big_plan = await a_big_plan(world)
    ctx = make_domain_context()

    entry = (
        _entry()
        .add_entity_created(ctx, inbox_task)
        .add_entity_updated(ctx, big_plan)
        .add_entity_removed(ctx, inbox_task)
    )

    assert entry.entity_created_records == [EntitySummary.from_inbox_task(inbox_task)]
    assert entry.entity_updated_records == [EntitySummary.from_entity(big_plan)]
    assert entry.entity_removed_records == [EntitySummary.from_inbox_task(inbox_task)]


async def test_a_closed_entry_records_nothing_more(world: World) -> None:
    """Of any kind."""
    closed = _entry().close(make_domain_context())
    big_plan = await a_big_plan(world)
    ctx = make_domain_context()

    assert not closed.opened
    for add in (
        closed.add_entity_created,
        closed.add_entity_updated,
        closed.add_entity_removed,
    ):
        with pytest.raises(Exception, match="closed task generation log entry"):
            add(ctx, big_plan)
