"""Tests for an entry of the GC log."""

import pytest
from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_todo_task,
)
from jupiter.core.gc.log_entry import GCLogEntry
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp


def _entry() -> GCLogEntry:
    return GCLogEntry.new_log_entry(
        make_domain_context(),
        EntityId("2"),
        [SyncTarget.TODO_TASKS, SyncTarget.BIG_PLANS],
    )


def test_a_new_entry_is_open_and_empty() -> None:
    """Named for its targets and when it ran."""
    entry = _entry()

    assert entry.opened
    assert entry.entity_records == []
    assert entry.gc_targets == [SyncTarget.TODO_TASKS, SyncTarget.BIG_PLANS]
    assert str(entry.name).startswith("GC Log Entry for todo-tasks,big-plans at ")


def test_the_name_says_the_targets_and_the_time() -> None:
    """In that order."""
    at = Timestamp.from_components(2026, 6, 15, 9, 0)

    name = GCLogEntry.build_name([SyncTarget.HABITS], at)

    assert str(name) == f"GC Log Entry for habits at {at}"


async def test_an_open_entry_records_what_was_collected(world: World) -> None:
    """Inbox tasks with their own tag."""
    inbox_task = await a_todo_task(world)
    big_plan = await a_big_plan(world)

    entry = (
        _entry()
        .add_entity(make_domain_context(), inbox_task)
        .add_entity(make_domain_context(), big_plan)
    )

    assert entry.entity_records == [
        EntitySummary.from_inbox_task(inbox_task),
        EntitySummary.from_entity(big_plan),
    ]
    assert entry.entity_records[0].entity_tag == NamedEntityTag.from_inbox_task()
    assert entry.entity_records[1].entity_tag == NamedEntityTag.BIG_PLAN


async def test_a_closed_entry_records_nothing_more(world: World) -> None:
    """It is done."""
    closed = _entry().close(make_domain_context())

    assert not closed.opened
    with pytest.raises(Exception, match="closed GC log entry"):
        closed.add_entity(make_domain_context(), await a_big_plan(world))
