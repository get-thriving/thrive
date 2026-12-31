"""Tests for removing a chore stack."""

import pytest
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.use_case.remove import (
    ChoreStackRemoveArgs,
    ChoreStackRemoveUseCase,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_stack_link,
    load_chore,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_stack_is_removed_with_what_it_owns_and_its_chores_stay(
    world: World,
) -> None:
    """Nothing it had is left, but its chores."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    await dress_up(world, chore_stack_link(stack), publish=True)

    await world.execute(
        ChoreStackRemoveUseCase, ChoreStackRemoveArgs(ref_id=stack.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(ChoreStack).load_by_id(stack.ref_id, allow_archived=True)
    left = await what_hangs_off(world, chore_stack_link(stack))
    assert all(found == [] for found in left.values()), left
    assert (await load_chore(world, chore)).stack_ref_id is None


async def test_a_writer_can_remove_a_shared_stack(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_chore_stack(world)
    await invite(world, chore_stack_link(stack), bob, level=AccessLevel.WRITER)
    await invite(world, chore_stack_link(stack), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreStackRemoveUseCase,
            ChoreStackRemoveArgs(ref_id=stack.ref_id),
            as_user=carol,
        )
    await world.execute(
        ChoreStackRemoveUseCase, ChoreStackRemoveArgs(ref_id=stack.ref_id), as_user=bob
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(ChoreStack).load_by_id(stack.ref_id, allow_archived=True)
