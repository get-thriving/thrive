"""Tests for loading the access a user has to an entity."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.get_access_level_for_entity import (
    GetAccessLevelForEntityService,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.testing.world import World


async def test_the_maker_of_an_entity_owns_it(world: World) -> None:
    """From when it is made."""
    todo = await a_todo(world)

    async with world.uow() as uow:
        status = await GetAccessLevelForEntityService().do_it(
            uow, todo, world.user_ref_id
        )

    assert status.access_level == AccessLevel.OWNER


async def test_a_user_it_is_shared_with_has_the_level_shared(world: World) -> None:
    """And no more."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.COMMENTER)

    async with world.uow() as uow:
        status = await GetAccessLevelForEntityService().do_it(uow, todo, bob)

    assert status.access_level == AccessLevel.COMMENTER


async def test_anyone_else_has_no_access(world: World) -> None:
    """Which is an error."""
    bob = await another_user(world)
    todo = await a_todo(world)

    async with world.uow() as uow:
        with pytest.raises(UserNotAllowedAccessToEntityError, match="no access"):
            await GetAccessLevelForEntityService().do_it(uow, todo, bob)
