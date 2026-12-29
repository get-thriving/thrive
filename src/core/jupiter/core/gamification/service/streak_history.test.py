"""Tests for the last days of the streaks of a user."""

from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.gamification.service.streak_history import StreakHistoryService
from jupiter.core.gamification.testing.builders import do_a_habit_on, do_a_task_on
from jupiter.core.gamification.user_streak_history import UserStreakHistory
from jupiter.core.testing.world import World
from jupiter.framework.base.timestamp import Timestamp


async def _history(world: World) -> UserStreakHistory:
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await StreakHistoryService().do_it(
            uow, user, workspace, world.time.get_current_time()
        )


async def test_starts_on_a_monday_and_ends_today(world: World) -> None:
    """Thirteen weeks, the current one as far as it got."""
    world.time.set(Timestamp.from_components(2026, 6, 17, 9, 0))

    days = (await _history(world)).days

    assert [str(days[0].date), str(days[-1].date)] == ["2026-03-23", "2026-06-17"]
    assert len(days) == 12 * 7 + 3
    assert all(day.inbox_task_cnt == day.habit_inbox_task_cnt == 0 for day in days)


async def test_says_what_was_done_on_each_day(world: World) -> None:
    """And which ones were of a vacation."""
    await a_vacation(world, "Lisbon", "2026-06-18", "2026-06-30")
    habit = await a_habit(world)
    await do_a_task_on(world, 15)
    await do_a_habit_on(world, habit, 15, 17)
    world.time.set(Timestamp.from_components(2026, 6, 18, 9, 0))

    days = (await _history(world)).days

    assert [
        (
            str(day.date),
            day.inbox_task_cnt,
            day.habit_inbox_task_cnt,
            day.is_vacation,
        )
        for day in days[-4:]
    ] == [
        ("2026-06-15", 2, 1, False),
        ("2026-06-16", 0, 0, False),
        ("2026-06-17", 1, 1, False),
        ("2026-06-18", 0, 0, True),
    ]
