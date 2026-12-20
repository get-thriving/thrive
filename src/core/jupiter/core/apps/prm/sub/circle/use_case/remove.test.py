"""Tests for removing a circle."""

import pytest
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.circle.use_case.remove import (
    CircleRemoveArgs,
    CircleRemoveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    circles_of,
    load_person,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World


async def test_a_removed_circle_lets_go_of_its_persons(world: World) -> None:
    """Who stay."""
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])

    await world.execute(CircleRemoveUseCase, CircleRemoveArgs(ref_id=friends.ref_id))

    async with world.uow() as uow:
        gone = await uow.get_for(Circle).load_optional_by_id(
            friends.ref_id, allow_archived=True
        )
    assert gone is None
    assert await circles_of(world, grace) == set()
    assert await load_person(world, grace) is not None


async def test_a_stranger_cannot_remove_it(world: World) -> None:
    """Only who can write it."""
    bob = await another_user(world)
    friends = await a_circle(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            CircleRemoveUseCase, CircleRemoveArgs(ref_id=friends.ref_id), as_user=bob
        )
