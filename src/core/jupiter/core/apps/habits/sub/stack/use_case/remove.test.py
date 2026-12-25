"""Tests for removing a habit stack."""

import pytest
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.use_case.remove import (
    HabitStackRemoveArgs,
    HabitStackRemoveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_stack_link,
    load_habit,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_stack_is_removed_with_what_it_owns_and_its_habits_stay(
    world: World,
) -> None:
    """Nothing it had is left, but its habits."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    await dress_up(world, habit_stack_link(stack), publish=True)

    await world.execute(
        HabitStackRemoveUseCase, HabitStackRemoveArgs(ref_id=stack.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(HabitStack).load_by_id(stack.ref_id, allow_archived=True)
    left = await what_hangs_off(world, habit_stack_link(stack))
    assert all(found == [] for found in left.values()), left
    assert (await load_habit(world, habit)).stack_ref_id is None


async def test_a_writer_can_remove_a_shared_stack(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_habit_stack(world)
    await invite(world, habit_stack_link(stack), bob, level=AccessLevel.WRITER)
    await invite(world, habit_stack_link(stack), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitStackRemoveUseCase,
            HabitStackRemoveArgs(ref_id=stack.ref_id),
            as_user=carol,
        )
    await world.execute(
        HabitStackRemoveUseCase, HabitStackRemoveArgs(ref_id=stack.ref_id), as_user=bob
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(HabitStack).load_by_id(stack.ref_id, allow_archived=True)
