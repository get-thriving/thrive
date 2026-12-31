"""Tests for archiving a chore."""

import pytest
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    chore_link,
    load_chore,
)
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.chores.use_case.archive import (
    ChoreArchiveArgs,
    ChoreArchiveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_chore_is_archived_with_all_it_owns(world: World) -> None:
    """Its task, links, note and publishing."""
    chore = await a_dressed_up_chore(world)

    await world.execute(ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id))

    assert (await load_chore(world, chore)).archived
    left = await what_hangs_off(world, chore_link(chore))
    assert all(found == [True] for found in left.values()), left


async def test_a_writer_can_archive_a_shared_chore(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await invite(world, chore_link(chore), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id), as_user=carol
        )
    await world.execute(
        ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id), as_user=bob
    )

    assert (await load_chore(world, chore)).archived
    assert (await what_hangs_off(world, chore_link(chore)))["inbox_tasks"] == [True]


async def test_chores_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    chore = await a_chore(world)
    await world.set_workspace_feature(WorkspaceFeature.CHORES, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id))
