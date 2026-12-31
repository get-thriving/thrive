"""Tests for archiving a habit stack."""

import pytest
from jupiter.core.apps.habits.sub.stack.use_case.archive import (
    HabitStackArchiveArgs,
    HabitStackArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_stack_link,
    load_habit,
    load_habit_stack,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_stack_is_archived_with_what_it_owns_and_its_habits_stay(
    world: World,
) -> None:
    """Its links, note and publishing go; its habits are on their own again."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    await dress_up(world, habit_stack_link(stack), publish=True)

    await world.execute(
        HabitStackArchiveUseCase, HabitStackArchiveArgs(ref_id=stack.ref_id)
    )

    assert (await load_habit_stack(world, stack)).archived
    hanging = await what_hangs_off(world, habit_stack_link(stack))
    assert hanging["publish_entities"] == [True]
    assert hanging["notes"] == [True]
    stayed = await load_habit(world, habit)
    assert (stayed.archived, stayed.stack_ref_id) == (False, None)


async def test_a_writer_can_archive_a_shared_stack(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_habit_stack(world)
    await invite(world, habit_stack_link(stack), bob, level=AccessLevel.WRITER)
    await invite(world, habit_stack_link(stack), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HabitStackArchiveUseCase,
            HabitStackArchiveArgs(ref_id=stack.ref_id),
            as_user=carol,
        )
    await world.execute(
        HabitStackArchiveUseCase,
        HabitStackArchiveArgs(ref_id=stack.ref_id),
        as_user=bob,
    )

    assert (await load_habit_stack(world, stack)).archived
