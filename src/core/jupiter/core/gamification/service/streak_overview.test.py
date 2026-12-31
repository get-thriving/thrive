"""Tests for the overview of the streaks of a user."""

from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gamification.testing.builders import (
    do_a_habit_on,
    do_a_task_on,
    june_run,
    mark_habit_on,
    streaks_of,
)
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp


async def test_with_nothing_done_there_are_none(world: World) -> None:
    """Neither now nor before."""
    overview = await streaks_of(world)

    nothing = UserStreak(None, None, None, has_today=False)
    assert overview.today == ADate.from_str("2026-06-15")
    assert (overview.any_task, overview.any_habit) == (nothing, nothing)
    assert overview.vacation_until is None


async def test_a_streak_waits_for_today_and_ends_with_it(world: World) -> None:
    """It is there all of the next day, and gone on the one after."""
    await do_a_task_on(world, 15, 16)
    today = await streaks_of(world)
    world.time.advance(days=1)
    tomorrow = await streaks_of(world)
    world.time.advance(days=1)
    after = await streaks_of(world)

    run = june_run(2, 15, 16)
    assert today.any_task == UserStreak(run, None, run, has_today=True)
    assert tomorrow.any_task == UserStreak(run, None, run, has_today=False)
    assert after.any_task == UserStreak(None, run, run, has_today=False)


async def test_a_day_starts_at_midnight_for_the_user(world: World) -> None:
    """An hour before the one of the server, in the summer in London."""
    world.time.set(Timestamp.from_components(2026, 6, 15, 23, 30))

    assert (await streaks_of(world)).today == ADate.from_str("2026-06-16")


async def test_a_vacation_keeps_the_streaks(world: World) -> None:
    """With nothing done on it."""
    await do_a_task_on(world, 15)
    await a_vacation(world, "Lisbon", "2026-06-16", "2026-06-19")

    world.time.set(Timestamp.from_components(2026, 6, 18, 9, 0))
    during = await streaks_of(world)
    world.time.set(Timestamp.from_components(2026, 6, 20, 9, 0))
    after = await streaks_of(world)
    world.time.set(Timestamp.from_components(2026, 6, 21, 9, 0))
    missed = await streaks_of(world)

    assert during.vacation_until == ADate.from_str("2026-06-19")
    assert during.any_task.current_run == june_run(1, 15, 15)
    assert after.vacation_until is None
    assert after.any_task.current_run == june_run(1, 15, 15)
    assert missed.any_task.current_run is None


async def test_only_a_daily_habit_can_be_missed(world: World) -> None:
    """A weekly one keeps the streak until there is a day to do a daily one on."""
    await do_a_habit_on(world, await a_habit(world), 15)
    daily = await a_habit(world, "Run", period=RecurringTaskPeriod.DAILY)
    await mark_habit_on(world, daily, 18)

    world.time.set(Timestamp.from_components(2026, 6, 18, 9, 0))
    before = await streaks_of(world)
    world.time.set(Timestamp.from_components(2026, 6, 19, 9, 0))
    after = await streaks_of(world)

    assert before.any_habit is not None
    assert after.any_habit is not None
    assert before.any_task.current_run is None
    assert before.any_habit.current_run == june_run(1, 15, 15)
    assert after.any_habit.current_run is None


async def test_without_habits_there_is_no_streak_of_them(world: World) -> None:
    """The one of any task stays."""
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    overview = await streaks_of(world)

    assert overview.any_habit is None
