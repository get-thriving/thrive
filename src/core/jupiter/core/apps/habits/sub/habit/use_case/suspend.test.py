"""Tests for suspending a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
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


async def test_a_suspended_habit_stays_suspended(world: World) -> None:
    """Suspending it again changes nothing."""
    habit = await a_habit(world)

    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))
    once = await load_habit(world, habit)
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))

    assert once.suspended
    assert (await load_habit(world, habit)).version == once.version


async def test_a_writer_suspends_a_shared_habit_but_a_reader_cannot(
    world: World,
) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await invite(world, habit_link(habit), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id), as_user=carol
        )
    await world.execute(
        HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id), as_user=bob
    )

    assert (await load_habit(world, habit)).suspended
