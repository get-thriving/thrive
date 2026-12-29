"""Tests for working out the streak of a habit."""

from jupiter.core.apps.habits.habit_streak import HabitStreak
from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.load_streak import (
    LoadHabitStreakService,
)
from jupiter.core.apps.habits.testing.builders import a_habit, an_inactive_period
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId

_DONE = InboxTaskStatus.DONE
_OPEN = InboxTaskStatus.NOT_STARTED


def _june(day: int) -> ADate:
    return ADate.from_components(2026, 6, day)


def _run(days: int, start: int, end: int) -> StreakRun:
    return StreakRun(days=days, start_date=_june(start), end_date=_june(end))


async def _mark(
    world: World, habit: Habit, days: dict[int, list[InboxTaskStatus]]
) -> None:
    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).upsert_all(
            [
                HabitStreakMark.new_mark(
                    world.domain_context(),
                    habit_ref_id=habit.ref_id,
                    date=_june(day),
                    statuses={
                        EntityId(str(100 + idx)): status
                        for idx, status in enumerate(statuses)
                    },
                )
                for day, statuses in days.items()
            ]
        )


async def _streak(world: World, habit: Habit, today: int) -> HabitStreak:
    async with world.uow() as uow:
        return await LoadHabitStreakService().do_it(uow, habit, _june(today))


async def test_a_new_habit_has_none(world: World) -> None:
    """Its task is still to be done."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)

    assert await _streak(world, habit, 15) == HabitStreak(None, None)


async def test_a_day_counts_when_all_its_tasks_are_done(world: World) -> None:
    """One left open breaks the run, a day with none does not."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await _mark(
        world,
        habit,
        {1: [_DONE], 2: [_DONE, _DONE], 4: [_DONE], 5: [_DONE, _OPEN], 6: [_DONE]},
    )

    assert await _streak(world, habit, 7) == HabitStreak(_run(1, 6, 6), _run(3, 1, 4))
    assert await _streak(world, habit, 5) == HabitStreak(_run(3, 1, 4), _run(3, 1, 4))


async def test_a_missed_day_ends_it(world: World) -> None:
    """The best one stays."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await _mark(world, habit, {1: [_DONE], 2: [_OPEN]})

    assert await _streak(world, habit, 3) == HabitStreak(None, _run(1, 1, 1))


async def test_inactive_days_are_skipped(world: World) -> None:
    """Done or not."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await _mark(world, habit, {1: [_DONE], 2: [_OPEN], 3: [_DONE], 4: [_DONE]})
    await an_inactive_period(world, habit, _june(2), _june(3))

    assert await _streak(world, habit, 5) == HabitStreak(_run(2, 1, 4), _run(2, 1, 4))


async def test_the_days_of_a_week_are_missed_when_it_is_over(world: World) -> None:
    """And those to come are not counted, even if the task is done."""
    habit = await a_habit(world)
    await _mark(world, habit, {day: [_DONE] for day in range(1, 8)})
    await _mark(world, habit, {day: [_OPEN] for day in range(8, 15)})

    assert (await _streak(world, habit, 3)).current_run == _run(3, 1, 3)
    assert (await _streak(world, habit, 12)).current_run == _run(7, 1, 7)
    assert await _streak(world, habit, 15) == HabitStreak(None, _run(7, 1, 7))
