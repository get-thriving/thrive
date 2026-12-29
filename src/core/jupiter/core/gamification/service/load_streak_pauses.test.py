"""Tests for loading the days which pause the streaks."""

from jupiter.core.apps.habits.testing.builders import a_habit, an_inactive_period
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.gamification.streak_pauses import StreakPauses
from jupiter.core.gamification.testing.builders import mark_habit_on
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp


def _june(day: int) -> ADate:
    return ADate.from_components(2026, 6, day)


async def _pauses(world: World, start: int = 1, end: int = 30) -> StreakPauses:
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await LoadStreakPausesService().do_it(
            uow, user, workspace, _june(start), _june(end)
        )


async def test_there_are_none_in_a_new_workspace(world: World) -> None:
    """No vacations and no habits."""
    assert await _pauses(world) == StreakPauses([], frozenset())


async def test_a_vacation_put_away_ends_when_it_was(world: World) -> None:
    """One that is over keeps its days, one that never came has none."""
    await a_vacation(world, "Lisbon", "2026-06-20", "2026-06-25")
    over = await a_vacation(world, "Paris", "2026-06-01", "2026-06-05")
    cut_short = await a_vacation(world, "Rome", "2026-06-14", "2026-06-18")
    called_off = await a_vacation(world, "Berlin", "2026-06-28", "2026-06-30")
    # It is the 16th in London already.
    world.time.set(Timestamp.from_components(2026, 6, 15, 23, 30))
    for result in (over, cut_short, called_off):
        await world.execute(
            VacationArchiveUseCase,
            VacationArchiveArgs(ref_id=result.new_vacation.ref_id),
        )

    pauses = await _pauses(world)

    assert [day for day in range(1, 31) if pauses.is_vacation(_june(day))] == [
        *(1, 2, 3, 4, 5),
        *(14, 15, 16),
        *(20, 21, 22, 23, 24, 25),
    ]


async def test_only_daily_habits_make_a_day_one_to_do_a_habit_on(
    world: World,
) -> None:
    """Between the two dates, and where they are not inactive."""
    daily = await a_habit(world, "Run", period=RecurringTaskPeriod.DAILY)
    weekly = await a_habit(world, "Read a book")
    await mark_habit_on(world, daily, 1, 2, 3, 4, 5)
    await mark_habit_on(world, weekly, 6)
    await an_inactive_period(world, daily, _june(3), _june(4))

    pauses = await _pauses(world, start=2, end=10)

    assert pauses.daily_habit_dates == {_june(2), _june(5)}
