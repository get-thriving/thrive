"""Tests for an entry of the stats log."""

import pytest
from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_todo_task,
)
from jupiter.core.stats.log_entry import StatsLogEntry
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId

TODAY = ADate.from_str("2026-06-15")


def _entry() -> StatsLogEntry:
    return StatsLogEntry.new_log_entry(
        make_domain_context(),
        EntityId("2"),
        [SyncTarget.HABITS, SyncTarget.BIG_PLANS],
        TODAY,
        filter_habit_ref_ids=[EntityId("8")],
    )


def test_a_new_entry_is_open_and_empty() -> None:
    """Named for its targets and its day, with the filters it ran with."""
    entry = _entry()

    assert entry.opened
    assert entry.entity_records == []
    assert entry.today == TODAY
    assert entry.filter_habit_ref_ids == [EntityId("8")]
    assert entry.filter_big_plan_ref_ids is None
    assert str(entry.name) == f"Stats Log Entry for habits,big-plans at {TODAY}"


async def test_an_open_entry_records_what_was_updated(world: World) -> None:
    """Inbox tasks with their own tag."""
    inbox_task = await a_todo_task(world)
    big_plan = await a_big_plan(world)

    entry = (
        _entry()
        .add_entity_updated(make_domain_context(), inbox_task)
        .add_entity_updated(make_domain_context(), big_plan)
    )

    assert entry.entity_records == [
        EntitySummary.from_inbox_task(inbox_task),
        EntitySummary.from_entity(big_plan),
    ]


async def test_a_closed_entry_records_nothing_more(world: World) -> None:
    """It is done."""
    closed = _entry().close(make_domain_context())

    assert not closed.opened
    with pytest.raises(Exception, match="closed stats log entry"):
        closed.add_entity_updated(make_domain_context(), await a_big_plan(world))
