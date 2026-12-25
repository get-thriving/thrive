"""Tests for taking a habit out of suspension."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.unsuspend import (
    HabitUnsuspendArgs,
    HabitUnsuspendUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    habit_link,
    load_habit,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_suspended_habit_is_taken_out_of_suspension(world: World) -> None:
    """And one that was not stays as it is."""
    habit = await a_habit(world)
    await world.execute(HabitUnsuspendUseCase, HabitUnsuspendArgs(ref_id=habit.ref_id))
    assert (await load_habit(world, habit)).version == habit.version

    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))
    await world.execute(HabitUnsuspendUseCase, HabitUnsuspendArgs(ref_id=habit.ref_id))

    assert not (await load_habit(world, habit)).suspended


async def test_a_reader_cannot_take_it_out_of_suspension(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitUnsuspendUseCase,
            HabitUnsuspendArgs(ref_id=habit.ref_id),
            as_user=bob,
        )
