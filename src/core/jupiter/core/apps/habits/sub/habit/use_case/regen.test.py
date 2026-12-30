"""Tests for generating the tasks of a habit again."""

import pytest
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.regen import (
    HabitRegenArgs,
    HabitRegenUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    habit_link,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.update_action import UpdateAction


async def _lose_its_tasks(world: World, habit: Habit) -> None:
    for task in await tasks_of(world, habit):
        async with world.uow() as uow:
            await InboxTaskRemoveService().do_it(
                world.domain_context(), uow, NoOpProgressReporter(), task
            )


async def test_the_task_for_this_week_is_made_again(world: World) -> None:
    """When it went missing."""
    habit = await a_habit(world)
    await _lose_its_tasks(world, habit)

    await world.execute(HabitRegenUseCase, HabitRegenArgs(ref_id=habit.ref_id))

    assert len(await tasks_of(world, habit)) == 1


async def test_the_tasks_follow_the_habit_again(world: World) -> None:
    """Even when nothing seems to have changed."""
    habit = await a_habit(world)
    async with world.uow() as uow:
        stored = await uow.get_for(Habit).load_by_id(habit.ref_id)
        await uow.get_for(Habit).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.change_to(HabitName("Feed the cat")),
                aspect_ref_id=UpdateAction.do_nothing(),
                chapter_ref_id=UpdateAction.do_nothing(),
                goal_ref_id=UpdateAction.do_nothing(),
                stack_ref_id=UpdateAction.do_nothing(),
                is_key=UpdateAction.do_nothing(),
                gen_params=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
                repeats_in_period_count=UpdateAction.do_nothing(),
                repeats_strategy=UpdateAction.do_nothing(),
                suspended=UpdateAction.do_nothing(),
            )
        )

    await world.execute(HabitRegenUseCase, HabitRegenArgs(ref_id=habit.ref_id))

    (task,) = await tasks_of(world, habit)
    assert str(task.name).startswith("Feed the cat")


async def test_a_writer_regenerates_a_shared_habit(world: World) -> None:
    """In the owner's workspace, where the habit and its tasks are."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await _lose_its_tasks(world, habit)

    await world.execute(
        HabitRegenUseCase, HabitRegenArgs(ref_id=habit.ref_id), as_user=bob
    )

    (task,) = await tasks_of(world, habit)
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )


async def test_a_reader_cannot_regenerate_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitRegenUseCase, HabitRegenArgs(ref_id=habit.ref_id), as_user=bob
        )


async def test_a_writer_regenerates_it_for_the_day_of_its_owner(world: World) -> None:
    """Even when it is already the next day for the writer."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await _lose_its_tasks(world, habit)

    await world.execute(
        HabitRegenUseCase, HabitRegenArgs(ref_id=habit.ref_id), as_user=bob
    )

    assert [task.due_date for task in await tasks_of(world, habit)] == [
        ADate.from_str("2026-06-30")
    ]
