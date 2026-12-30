"""Tests for what is said about the habits of the day."""

import pytest
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    an_inactive_period,
    tasks_of,
    update_habit,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import put_task_in_status
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.service.say_habits_of_the_day import (
    SayHabitsOfTheDayService,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.timestamp import Timestamp

_DAILY = RecurringTaskPeriod.DAILY


async def _say(world: World) -> Notification | None:
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await SayHabitsOfTheDayService().do_it(
            uow, user, workspace, world.time.get_current_time()
        )


async def _set(world: World, habit: Habit, status: InboxTaskStatus) -> None:
    for task in await tasks_of(world, habit):
        await put_task_in_status(world, task, status)


async def test_the_habits_left_are_named(world: World) -> None:
    """Those with a task due today, for as long as today lasts."""
    await register(world)
    await a_habit(world, "Read", period=_DAILY)
    await a_habit(world, "Stretch", period=_DAILY)

    said = await _say(world)

    assert said is not None
    assert said.title == "2 habits left today"
    assert said.text == "Read, Stretch"
    assert str(said.path) == "/app/workspace/core/inbox-tasks"
    # Midnight in London, where they live.
    assert said.expires_at == Timestamp.from_components(2026, 6, 15, 23, 0)


@pytest.mark.parametrize("status", [InboxTaskStatus.DONE, InboxTaskStatus.NOT_DONE])
async def test_a_habit_done_or_given_up_is_not_left(
    world: World, status: InboxTaskStatus
) -> None:
    """And with none left, nothing is said, not even well done."""
    await register(world)
    await _set(world, await a_habit(world, "Read", period=_DAILY), status)
    stretch = await a_habit(world, "Stretch", period=_DAILY)

    said = await _say(world)
    assert said is not None
    assert (said.title, said.text) == ("1 habit left today", "Stretch")

    await _set(world, stretch, status)
    assert await _say(world) is None


async def test_a_habit_started_is_still_left(world: World) -> None:
    """It isn't done yet."""
    await register(world)
    habit = await a_habit(world, "Read", period=_DAILY)
    await _set(world, habit, InboxTaskStatus.IN_PROGRESS)

    assert await _say(world) is not None


async def test_a_task_of_another_day_does_not_count(world: World) -> None:
    """Not one of later this week, and not one of a day that is over."""
    await register(world)
    await a_habit(world, "Clean", period=RecurringTaskPeriod.WEEKLY)
    assert await _say(world) is None

    await a_habit(world, "Read", period=_DAILY)
    world.time.advance(days=1)
    assert await _say(world) is None


async def test_a_habit_that_is_off_does_not_count(world: World) -> None:
    """Suspended, or in a period the user marked as inactive."""
    await register(world)
    today = world.time.get_current_date()
    read = await a_habit(world, "Read", period=_DAILY)
    stretch = await a_habit(world, "Stretch", period=_DAILY)
    async with world.uow() as uow:
        await uow.get_for(Habit).save(update_habit(read, suspended=True))
    await an_inactive_period(world, stretch, today, today)

    assert await _say(world) is None


async def test_today_is_the_users(world: World) -> None:
    """In the evening of New York, not in the next day of UTC."""
    await spend_the_evening_in_new_york(world)
    await register(world)
    await a_habit(world, "Read", period=_DAILY)

    said = await _say(world)

    assert said is not None
    assert said.expires_at == Timestamp.from_components(2026, 7, 1, 4, 0)


async def test_who_has_not_been_around_for_a_week_is_left_alone(world: World) -> None:
    """On any device. A week to the day still counts."""
    await register(world)
    world.time.advance(days=7)
    habit = await a_habit(world, "Read", period=_DAILY)
    assert await _say(world) is not None

    world.time.advance(days=1)
    await _set(world, habit, InboxTaskStatus.DONE)
    await a_habit(world, "Stretch", period=_DAILY)
    assert await _say(world) is None


async def test_many_habits_with_long_names_are_cut_short(world: World) -> None:
    """A push can only hold so much."""
    await register(world)
    await a_habit(world, "R" * 41, period=_DAILY)
    for number in range(5):
        await a_habit(world, f"Habit {number}", period=_DAILY)

    said = await _say(world)

    assert said is not None
    assert said.title == "6 habits left today"
    assert said.text == f"{'R' * 39}…, Habit 0, Habit 1, Habit 2 and 2 more"
