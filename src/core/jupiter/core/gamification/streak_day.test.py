"""Tests for the tasks done on a day of a streak."""

import dataclasses

from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.gamification.streak_day import StreakDay
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

_DAY = ADate.from_str("2026-06-15")
_CTX = make_domain_context()


def _task(ref_id: str, owner: NamedEntityTag = NamedEntityTag.TODO_TASK) -> InboxTask:
    task = InboxTask.new_inbox_task_for_todo(
        _CTX,
        inbox_task_collection_ref_id=EntityId("1"),
        todo_ref_id=EntityId("5"),
        name=InboxTaskName("Buy milk"),
        status=InboxTaskStatus.DONE,
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=None,
    )
    return dataclasses.replace(
        task,
        ref_id=EntityId(ref_id),
        owner=EntityLink.std(owner.value, EntityId("5")),
    )


def _new_day() -> StreakDay:
    return StreakDay.new_streak_day(_CTX, EntityId("3"), _DAY)


def _counts(day: StreakDay) -> tuple[bool, bool]:
    return day.counts_for(StreakKind.ANY_TASK), day.counts_for(StreakKind.ANY_HABIT)


def test_a_new_day_counts_for_nothing() -> None:
    """It is known by the log and the date."""
    day = _new_day()

    assert _counts(day) == (False, False)
    assert day.raw_key == day.key == (EntityId("3"), _DAY)


def test_a_task_counts_for_one_streak_and_a_habits_for_both() -> None:
    """Whoever's it is."""
    with_task = _new_day().add_task(_CTX, _task("10"))
    with_habit = _new_day().add_task(_CTX, _task("11", NamedEntityTag.HABIT))

    assert _counts(with_task) == (True, False)
    assert _counts(with_habit) == (True, True)


def test_a_task_is_added_once() -> None:
    """Again changes nothing."""
    day = _new_day().add_task(_CTX, _task("10"))

    assert day.add_task(_CTX, _task("10")) == day
    assert day.inbox_task_ref_ids == [EntityId("10")]


def test_removing_one_of_two_leaves_the_day_counted() -> None:
    """Removing the habit leaves the task."""
    habit = _task("11", NamedEntityTag.HABIT)
    day = _new_day().add_task(_CTX, _task("10")).add_task(_CTX, habit)

    without_habit = day.remove_task(_CTX, habit)

    assert _counts(without_habit) == (True, False)
    assert _counts(without_habit.remove_task(_CTX, _task("10"))) == (False, False)
