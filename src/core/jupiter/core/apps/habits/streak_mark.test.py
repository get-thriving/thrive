"""Tests for the record of a habit's streak."""

from jupiter.core.apps.habits.streak_mark import HabitStreakMark
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def _mark() -> HabitStreakMark:
    return HabitStreakMark.new_mark(
        make_domain_context(),
        habit_ref_id=EntityId("3"),
        date=ADate.from_str("2026-06-15"),
        statuses={EntityId("7"): InboxTaskStatus.NOT_STARTED},
    )


def test_a_new_mark_is_for_a_habit_and_a_day() -> None:
    """With the statuses of the tasks of the day."""
    mark = _mark()

    assert mark.habit.ref_id == EntityId("3")
    assert mark.date == ADate.from_str("2026-06-15")
    assert mark.statuses == {EntityId("7"): InboxTaskStatus.NOT_STARTED}


def test_its_key_is_the_habit_and_the_day() -> None:
    """One mark per habit per day."""
    assert _mark().raw_key == (EntityId("3"), ADate.from_str("2026-06-15"))


def test_a_status_changes_that_of_its_task() -> None:
    """And leaves the original as it was."""
    mark = _mark()

    updated = mark.update_status(
        make_domain_context(), EntityId("7"), InboxTaskStatus.DONE
    )

    assert updated.statuses == {EntityId("7"): InboxTaskStatus.DONE}
    assert mark.statuses == {EntityId("7"): InboxTaskStatus.NOT_STARTED}


def test_a_status_for_another_task_joins_the_others() -> None:
    """Several tasks can fall on one day."""
    updated = _mark().update_status(
        make_domain_context(), EntityId("8"), InboxTaskStatus.IN_PROGRESS
    )

    assert updated.statuses == {
        EntityId("7"): InboxTaskStatus.NOT_STARTED,
        EntityId("8"): InboxTaskStatus.IN_PROGRESS,
    }
