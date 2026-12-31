"""Tests for suspending a chore."""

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
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_suspended_chore_stays_suspended(world: World) -> None:
    """Suspending it again changes nothing."""
    chore = await a_chore(world)

    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id))
    once = await load_chore(world, chore)
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id))

    assert once.suspended
    assert (await load_chore(world, chore)).version == once.version


async def test_a_writer_suspends_a_shared_chore_but_a_reader_cannot(
    world: World,
) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await invite(world, chore_link(chore), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id), as_user=carol
        )
    await world.execute(
        ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id), as_user=bob
    )

    assert (await load_chore(world, chore)).suspended
