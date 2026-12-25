"""Tests for the service that keeps a habit's streak marks."""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.streak_recorder import (
    HabitStreakRecorderService,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    streak_marks_of,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_habit_task
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def _days(first: str, count: int) -> list[str]:
    start = ADate.from_str(first)
    return [str(start.add_days(offset)) for offset in range(count)]


async def _marks(world: World, habit: Habit) -> dict[str, dict[EntityId, str]]:
    return {
        str(mark.date): {
            ref_id: status.value for ref_id, status in mark.statuses.items()
        }
        for mark in await streak_marks_of(world, habit)
    }


async def _upsert(
    world: World, habit: Habit, today: str, *inbox_tasks: InboxTask
) -> None:
    async with world.uow() as uow:
        await HabitStreakRecorderService().upsert(
            world.domain_context(), uow, ADate.from_str(today), habit, inbox_tasks
        )


async def _update_with_status(world: World, habit: Habit, task: InboxTask) -> None:
    async with world.uow() as uow:
        await HabitStreakRecorderService().update_with_status(
            world.domain_context(), uow, habit, task
        )


async def test_upsert_marks_every_day_of_the_period(world: World) -> None:
    """Of a weekly habit, from Monday to Sunday, with the statuses given."""
    habit = await a_habit(world)
    (task,) = await tasks_of(world, habit)

    await _upsert(world, habit, "2026-06-24", task)

    marks = await _marks(world, habit)
    for day in _days("2026-06-22", 7):
        assert marks[day] == {task.ref_id: "not-started"}


async def test_upsert_marks_one_day_for_a_daily_habit(world: World) -> None:
    """The day of today."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)

    await _upsert(world, habit, "2026-06-20")

    marks = await _marks(world, habit)
    assert marks["2026-06-20"] == {}
    assert "2026-06-21" not in marks


async def test_upsert_replaces_the_statuses_of_a_day(world: World) -> None:
    """With those of the tasks given, the others being forgotten."""
    habit = await a_habit(world)
    (task,) = await tasks_of(world, habit)
    assert (await _marks(world, habit))["2026-06-15"] == {task.ref_id: "not-started"}

    await _upsert(world, habit, "2026-06-15")

    assert (await _marks(world, habit))["2026-06-15"] == {}


async def test_a_status_changes_on_the_days_of_its_period(world: World) -> None:
    """Of the period the task was made for, the others of the day kept."""
    habit = await a_habit(world)
    (generated,) = await tasks_of(world, habit)
    task = await store_habit_task(
        world,
        habit.ref_id,
        at=ADate.from_str("2026-06-17").to_timestamp_at_start_of_day(),
        completed_at=ADate.from_str("2026-06-18").to_timestamp_at_start_of_day(),
    )

    await _update_with_status(world, habit, task)

    marks = await _marks(world, habit)
    for day in _days("2026-06-15", 7):
        assert marks[day] == {generated.ref_id: "not-started", task.ref_id: "done"}


async def test_a_status_makes_the_days_it_lacks(world: World) -> None:
    """For a period with no marks yet, with that task alone."""
    habit = await a_habit(world)
    task = await store_habit_task(
        world,
        habit.ref_id,
        at=ADate.from_str("2026-06-01").to_timestamp_at_start_of_day(),
    )

    await _update_with_status(world, habit, task)

    marks = await _marks(world, habit)
    for day in _days("2026-06-01", 7):
        assert marks[day] == {task.ref_id: InboxTaskStatus.NOT_STARTED.value}
    assert "2026-06-08" not in marks
