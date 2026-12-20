"""Tests for removing a chore."""

import pytest
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    chore_link,
    what_else_hangs_off,
)
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.chores.use_case.remove import (
    ChoreRemoveArgs,
    ChoreRemoveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_chore_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing it had is left."""
    chore = await a_dressed_up_chore(world)

    await world.execute(ChoreRemoveUseCase, ChoreRemoveArgs(ref_id=chore.ref_id))

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Chore).load_by_id(chore.ref_id, allow_archived=True)
    left = await what_hangs_off(world, chore_link(chore))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, chore_link(chore))
    assert all(found == [] for found in left_else.values()), left_else


async def test_a_writer_can_remove_a_shared_chore(world: World) -> None:
    """From the owner's workspace; a reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await invite(world, chore_link(chore), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreRemoveUseCase, ChoreRemoveArgs(ref_id=chore.ref_id), as_user=carol
        )
    await world.execute(
        ChoreRemoveUseCase, ChoreRemoveArgs(ref_id=chore.ref_id), as_user=bob
    )

    assert (await what_hangs_off(world, chore_link(chore)))["inbox_tasks"] == []
