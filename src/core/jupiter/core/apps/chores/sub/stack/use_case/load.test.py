"""Tests for loading a chore stack."""

import pytest
from jupiter.core.apps.chores.sub.stack.use_case.archive import (
    ChoreStackArchiveArgs,
    ChoreStackArchiveUseCase,
)
from jupiter.core.apps.chores.sub.stack.use_case.load import (
    ChoreStackLoadArgs,
    ChoreStackLoadUseCase,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_stack_link,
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
    """Its chores, publishing, and their own access to it."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    await dress_up(world, chore_stack_link(stack), publish=True)

    result = await world.execute(
        ChoreStackLoadUseCase,
        ChoreStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
    )

    assert result.chore_stack.ref_id == stack.ref_id
    assert [it.ref_id for it in result.chores] == [chore.ref_id]
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_stack_is_loaded_only_when_asked(world: World) -> None:
    """As it was."""
    stack = await a_chore_stack(world)
    await world.execute(
        ChoreStackArchiveUseCase, ChoreStackArchiveArgs(ref_id=stack.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            ChoreStackLoadUseCase,
            ChoreStackLoadArgs(ref_id=stack.ref_id, allow_archived=False),
        )
    result = await world.execute(
        ChoreStackLoadUseCase,
        ChoreStackLoadArgs(ref_id=stack.ref_id, allow_archived=True),
    )

    assert result.chore_stack.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_chore_stack(world)
    await invite(world, chore_stack_link(stack), bob, level=AccessLevel.READER)

    result = await world.execute(
        ChoreStackLoadUseCase,
        ChoreStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
        as_user=bob,
    )

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreStackLoadUseCase,
            ChoreStackLoadArgs(ref_id=stack.ref_id, allow_archived=None),
            as_user=carol,
        )
