"""Tests for taking a chore out of suspension."""

import pytest
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    chore_link,
    load_chore,
)
from jupiter.core.apps.chores.use_case.suspend import (
    ChoreSuspendArgs,
    ChoreSuspendUseCase,
)
from jupiter.core.apps.chores.use_case.unsuspend import (
    ChoreUnsuspendArgs,
    ChoreUnsuspendUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_suspended_chore_is_taken_out_of_suspension(world: World) -> None:
    """And one that was not stays as it is."""
    chore = await a_chore(world)
    await world.execute(ChoreUnsuspendUseCase, ChoreUnsuspendArgs(ref_id=chore.ref_id))
    assert (await load_chore(world, chore)).version == chore.version

    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id))
    await world.execute(ChoreUnsuspendUseCase, ChoreUnsuspendArgs(ref_id=chore.ref_id))

    assert not (await load_chore(world, chore)).suspended


async def test_a_reader_cannot_take_it_out_of_suspension(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    chore = await a_chore(world)
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id))
    await invite(world, chore_link(chore), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreUnsuspendUseCase,
            ChoreUnsuspendArgs(ref_id=chore.ref_id),
            as_user=bob,
        )
