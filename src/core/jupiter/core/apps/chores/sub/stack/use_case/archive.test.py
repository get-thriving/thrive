"""Tests for archiving a chore stack."""

import pytest
from jupiter.core.apps.chores.sub.stack.use_case.archive import (
    ChoreStackArchiveArgs,
    ChoreStackArchiveUseCase,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_stack_link,
    load_chore,
    load_chore_stack,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_stack_is_archived_with_what_it_owns_and_its_chores_stay(
    world: World,
) -> None:
    """Its links, note and publishing go; its chores are on their own again."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    await dress_up(world, chore_stack_link(stack), publish=True)

    await world.execute(
        ChoreStackArchiveUseCase, ChoreStackArchiveArgs(ref_id=stack.ref_id)
    )

    assert (await load_chore_stack(world, stack)).archived
    hanging = await what_hangs_off(world, chore_stack_link(stack))
    assert hanging["publish_entities"] == [True]
    assert hanging["notes"] == [True]
    stayed = await load_chore(world, chore)
    assert (stayed.archived, stayed.stack_ref_id) == (False, None)


async def test_a_writer_can_archive_a_shared_stack(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_chore_stack(world)
    await invite(world, chore_stack_link(stack), bob, level=AccessLevel.WRITER)
    await invite(world, chore_stack_link(stack), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreStackArchiveUseCase,
            ChoreStackArchiveArgs(ref_id=stack.ref_id),
            as_user=carol,
        )
    await world.execute(
        ChoreStackArchiveUseCase,
        ChoreStackArchiveArgs(ref_id=stack.ref_id),
        as_user=bob,
    )

    assert (await load_chore_stack(world, stack)).archived
