"""Tests for loading a chore."""

import pytest
from jupiter.core.apps.chores.testing.builders import a_chore, chore_link
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.chores.use_case.archive import (
    ChoreArchiveArgs,
    ChoreArchiveUseCase,
)
from jupiter.core.apps.chores.use_case.load import ChoreLoadArgs, ChoreLoadUseCase
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


def _args(
    chore_ref_id: EntityId,
    *,
    allow_archived: bool | None = None,
    inbox_task_retrieve_offset: int | None = None,
) -> ChoreLoadArgs:
    return ChoreLoadArgs(
        ref_id=chore_ref_id,
        allow_archived=allow_archived,
        inbox_task_retrieve_offset=inbox_task_retrieve_offset,
    )


async def test_the_owner_loads_a_chore_with_what_hangs_off_it(world: World) -> None:
    """And their own access to it."""
    chore = await a_dressed_up_chore(world)

    result = await world.execute(ChoreLoadUseCase, _args(chore.ref_id))

    assert result.chore.ref_id == chore.ref_id
    assert len(result.inbox_tasks) == 1
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_chore_is_loaded_only_when_asked(world: World) -> None:
    """With its archived task."""
    chore = await a_chore(world)
    await world.execute(ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(ChoreLoadUseCase, _args(chore.ref_id, allow_archived=False))
    result = await world.execute(
        ChoreLoadUseCase, _args(chore.ref_id, allow_archived=True)
    )

    assert result.chore.archived
    assert [it.archived for it in result.inbox_tasks] == [True]


async def test_a_negative_offset_is_refused(world: World) -> None:
    """There is no page before the first."""
    chore = await a_chore(world)

    with pytest.raises(InputValidationError, match="inbox_task_retrieve_offset"):
        await world.execute(
            ChoreLoadUseCase, _args(chore.ref_id, inbox_task_retrieve_offset=-1)
        )


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.READER)

    result = await world.execute(ChoreLoadUseCase, _args(chore.ref_id), as_user=bob)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(ChoreLoadUseCase, _args(chore.ref_id), as_user=carol)
