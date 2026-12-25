"""Tests for loading a circle."""

import pytest
from jupiter.core.apps.prm.sub.circle.use_case.archive import (
    CircleArchiveArgs,
    CircleArchiveUseCase,
)
from jupiter.core.apps.prm.sub.circle.use_case.load import (
    CircleLoadArgs,
    CircleLoadUseCase,
)
from jupiter.core.apps.prm.testing.builders import a_circle
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_circle_is_loaded_archived_only_when_asked(world: World) -> None:
    """As it is stored."""
    friends = await a_circle(world)
    loaded = await world.execute(
        CircleLoadUseCase, CircleLoadArgs(ref_id=friends.ref_id, allow_archived=False)
    )
    await world.execute(CircleArchiveUseCase, CircleArchiveArgs(ref_id=friends.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            CircleLoadUseCase,
            CircleLoadArgs(ref_id=friends.ref_id, allow_archived=False),
        )
    archived = await world.execute(
        CircleLoadUseCase, CircleLoadArgs(ref_id=friends.ref_id, allow_archived=True)
    )

    assert loaded.circle.ref_id == friends.ref_id
    assert archived.circle.archived


async def test_a_stranger_cannot_load_it(world: World) -> None:
    """Only who can read it."""
    bob = await another_user(world)
    friends = await a_circle(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            CircleLoadUseCase,
            CircleLoadArgs(ref_id=friends.ref_id, allow_archived=False),
            as_user=bob,
        )
