"""Tests for what is said about a streak that ends tonight."""

from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.testing.builders import (
    do_a_habit_on,
    do_a_task_on,
    mark_habit_on,
)
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.service.say_streak_last_call import (
    SayStreakLastCallService,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.timestamp import Timestamp


async def _say_on(world: World, june_day: int) -> Notification | None:
    world.time.set(Timestamp.from_components(2026, 6, june_day, 20, 30))
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await SayStreakLastCallService().do_it(
            uow, user, workspace, world.time.get_current_time()
        )


async def test_any_task_keeps_a_streak_of_tasks(world: World) -> None:
    """And it is said how long it is, and that it ends tonight."""
    await do_a_task_on(world, 15, 16, 17)

    said = await _say_on(world, 18)

    assert said is not None
    assert said.title == "Your 3-day streak ends at midnight"
    assert said.text == "Any task keeps it."
    assert str(said.path) == "/app/workspace/core/inbox-tasks"
    assert said.expires_at == Timestamp.from_components(2026, 6, 18, 23, 0)


async def test_only_a_habit_keeps_a_streak_of_habits(world: World) -> None:
    """When a task has already kept the other one."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await do_a_habit_on(world, habit, 15, 16, 17)
    await mark_habit_on(world, habit, 18)
    await do_a_task_on(world, 18)

    said = await _say_on(world, 18)

    assert said is not None
    assert said.title == "Your 3-day habit streak ends at midnight"
    assert said.text == "Any habit keeps it."


async def test_a_habit_is_asked_for_when_it_keeps_both(world: World) -> None:
    """With each of them told when they are not as long."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await do_a_habit_on(world, habit, 16, 17, 18)
    await mark_habit_on(world, habit, 19)
    said = await _say_on(world, 19)
    assert said is not None
    assert said.title == "Your 3-day streaks end at midnight"
    assert said.text == "Any habit keeps them both."

    await do_a_task_on(world, 15)
    said = await _say_on(world, 19)
    assert said is not None
    assert said.title == "Your 4-day streak and 3-day habit streak end at midnight"


async def test_nothing_is_said_when_there_is_nothing_to_lose(world: World) -> None:
    """With no streak, a short one, one kept today, or one that is over."""
    assert await _say_on(world, 15) is None
    await do_a_task_on(world, 15, 16)
    assert await _say_on(world, 17) is None
    await do_a_task_on(world, 17)
    assert await _say_on(world, 17) is None
    assert await _say_on(world, 18) is not None
    assert await _say_on(world, 19) is None


async def test_a_day_that_does_not_count_ends_no_streak(world: World) -> None:
    """Like one of a vacation."""
    await do_a_task_on(world, 15, 16, 17)
    await a_vacation(world, start_date="2026-06-18", end_date="2026-06-20")

    assert await _say_on(world, 18) is None
