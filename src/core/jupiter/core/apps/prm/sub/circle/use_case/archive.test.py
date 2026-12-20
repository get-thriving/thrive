"""Tests for archiving a circle."""

import pytest
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.circle.use_case.archive import (
    CircleArchiveArgs,
    CircleArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import a_circle, a_person, circles_of
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World


async def test_an_archived_circle_loses_its_persons(world: World) -> None:
    """They stay, out of it."""
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])

    await world.execute(CircleArchiveUseCase, CircleArchiveArgs(ref_id=friends.ref_id))

    async with world.uow() as uow:
        stored = await uow.get_for(Circle).load_by_id(
            friends.ref_id, allow_archived=True
        )
    assert stored.archived
    assert await circles_of(world, grace) == set()


async def test_a_stranger_cannot_archive_it(world: World) -> None:
    """Only who can write it."""
    bob = await another_user(world)
    friends = await a_circle(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            CircleArchiveUseCase, CircleArchiveArgs(ref_id=friends.ref_id), as_user=bob
        )
