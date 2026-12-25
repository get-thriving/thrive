"""Tests for loading a habit stack."""

import pytest
from jupiter.core.apps.habits.sub.stack.use_case.archive import (
    HabitStackArchiveArgs,
    HabitStackArchiveUseCase,
)
from jupiter.core.apps.habits.sub.stack.use_case.load import (
    HabitStackLoadArgs,
    HabitStackLoadUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_stack_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_owner_loads_a_stack_with_what_hangs_off_it(world: World) -> None:
    """Its habits, publishing, and their own access to it."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    await dress_up(world, habit_stack_link(stack), publish=True)

    result = await world.execute(
        HabitStackLoadUseCase,
        HabitStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
    )

    assert result.habit_stack.ref_id == stack.ref_id
    assert [it.ref_id for it in result.habits] == [habit.ref_id]
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_stack_is_loaded_only_when_asked(world: World) -> None:
    """As it was."""
    stack = await a_habit_stack(world)
    await world.execute(
        HabitStackArchiveUseCase, HabitStackArchiveArgs(ref_id=stack.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            HabitStackLoadUseCase,
            HabitStackLoadArgs(ref_id=stack.ref_id, allow_archived=False),
        )
    result = await world.execute(
        HabitStackLoadUseCase,
        HabitStackLoadArgs(ref_id=stack.ref_id, allow_archived=True),
    )

    assert result.habit_stack.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_habit_stack(world)
    await invite(world, habit_stack_link(stack), bob, level=AccessLevel.READER)

    result = await world.execute(
        HabitStackLoadUseCase,
        HabitStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
        as_user=bob,
    )

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitStackLoadUseCase,
            HabitStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
            as_user=carol,
        )
