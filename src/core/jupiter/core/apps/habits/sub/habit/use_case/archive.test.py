"""Tests for archiving a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    habit_link,
    load_habit,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_habit_is_archived_with_all_it_owns(world: World) -> None:
    """Its task, links, note and publishing."""
    habit = await a_dressed_up_habit(world)

    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))

    assert (await load_habit(world, habit)).archived
    left = await what_hangs_off(world, habit_link(habit))
    assert all(found == [True] for found in left.values()), left


async def test_a_writer_can_archive_a_shared_habit(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)
    await invite(world, habit_link(habit), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id), as_user=carol
        )
    await world.execute(
        HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id), as_user=bob
    )

    assert (await load_habit(world, habit)).archived
    assert (await what_hangs_off(world, habit_link(habit)))["inbox_tasks"] == [True]


async def test_habits_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    habit = await a_habit(world)
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))
