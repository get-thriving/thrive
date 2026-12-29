"""Tests for changing a habit and syncing its tasks in one call."""

from typing import Any

import pytest
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.update import (
    HabitUpdateArgs,
    HabitUpdateResult,
    HabitUpdateUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.update_and_sync import (
    HabitUpdateAndSyncUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link, tasks_of
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import (
    AccessLevel,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    use_case: type[HabitUpdateUseCase],
    habit: Habit,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> HabitUpdateResult:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in HabitUpdateArgs.__dataclass_fields__
        if field != "ref_id"
    }
    return await world.execute(
        use_case, HabitUpdateArgs(ref_id=habit.ref_id, **actions), as_user=as_user
    )


async def test_its_tasks_take_the_change_at_once(world: World) -> None:
    """And the habit it returns is no longer waiting to be synced."""
    habit = await a_habit(world)

    result = await _update(
        world,
        HabitUpdateAndSyncUseCase,
        habit,
        name=HabitName("Feed the cat"),
        eisen=Eisen.URGENT,
    )

    (task,) = await tasks_of(world, habit)
    assert str(task.name).startswith("Feed the cat")
    assert task.eisen == Eisen.URGENT
    assert result.updated_habit.name == HabitName("Feed the cat")
    assert not result.updated_habit.is_sync_pending
    assert result.updated_habit.synced.name == HabitName("Feed the cat")


async def test_the_plain_update_leaves_them_for_a_sync(world: World) -> None:
    """The same change, with the tasks as they were."""
    habit = await a_habit(world)

    result = await _update(
        world, HabitUpdateUseCase, habit, name=HabitName("Feed the cat")
    )

    (task,) = await tasks_of(world, habit)
    assert str(task.name).startswith("Read a book")
    assert result.updated_habit.is_sync_pending


async def test_a_writer_syncs_a_shared_habit_where_it_is(world: World) -> None:
    """In the owner's workspace; a reader can do neither."""
    bob = await another_user(world, "Bob", "bob@example.com")
    carol = await another_user(world, "Carol", "carol@example.com")
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await invite(world, habit_link(habit), carol, level=AccessLevel.READER)

    await _update(
        world,
        HabitUpdateAndSyncUseCase,
        habit,
        name=HabitName("Feed the cat"),
        as_user=bob,
    )

    (task,) = await tasks_of(world, habit)
    assert str(task.name).startswith("Feed the cat")
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            HabitUpdateAndSyncUseCase,
            habit,
            name=HabitName("Mine"),
            as_user=carol,
        )


async def test_a_writer_syncs_it_for_the_day_of_its_owner(world: World) -> None:
    """No task is made for the writer's, though it is already the next one."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    await _update(
        world,
        HabitUpdateAndSyncUseCase,
        habit,
        name=HabitName("Feed the cat"),
        as_user=bob,
    )

    assert [task.due_date for task in await tasks_of(world, habit)] == [
        ADate.from_str("2026-06-30")
    ]
