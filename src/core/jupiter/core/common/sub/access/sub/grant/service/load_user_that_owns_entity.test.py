"""Tests for loading the user who owns an entity."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.load_user_that_owns_entity import (
    LoadUserThatOwnsEntityService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    store_grant,
    store_status,
    todo_link,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def test_the_owner_is_the_maker(world: World) -> None:
    """Not someone it is shared with."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.WRITER)

    async with world.uow() as uow:
        owner = await LoadUserThatOwnsEntityService().do_it(uow, todo)

    assert owner.ref_id == world.user_ref_id


async def test_an_entity_no_one_owns_has_no_owner(world: World) -> None:
    """Which is an error."""
    async with world.uow() as uow:
        with pytest.raises(InputValidationError, match="No owner"):
            await LoadUserThatOwnsEntityService().do_it(uow, todo_link(EntityId("99")))


async def test_an_owner_who_is_not_there_is_an_error(world: World) -> None:
    """Say a user that was removed."""
    todo = todo_link(EntityId("99"))
    grant = await store_grant(world, todo, EntityId("404"), AccessLevel.OWNER)
    await store_status(world, todo, EntityId("404"), grant.ref_id, AccessLevel.OWNER)

    async with world.uow() as uow:
        with pytest.raises(InputValidationError, match="does not exist"):
            await LoadUserThatOwnsEntityService().do_it(uow, todo)
