"""Tests for removing a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.remove import (
    HabitRemoveArgs,
    HabitRemoveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    habit_link,
    what_else_hangs_off,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_habit_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing it had is left."""
    habit = await a_dressed_up_habit(world)

    await world.execute(HabitRemoveUseCase, HabitRemoveArgs(ref_id=habit.ref_id))

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Habit).load_by_id(habit.ref_id, allow_archived=True)
    left = await what_hangs_off(world, habit_link(habit))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, habit_link(habit))
    assert all(found == [] for found in left_else.values()), left_else


async def test_a_writer_can_remove_a_shared_habit(world: World) -> None:
    """From the owner's workspace; a reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await invite(world, habit_link(habit), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitRemoveUseCase, HabitRemoveArgs(ref_id=habit.ref_id), as_user=carol
        )
    await world.execute(
        HabitRemoveUseCase, HabitRemoveArgs(ref_id=habit.ref_id), as_user=bob
    )

    assert (await what_hangs_off(world, habit_link(habit)))["inbox_tasks"] == []
