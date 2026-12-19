"""Tests for finding who owns entities."""

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.service.owner_user_ref_ids_for_entities import (
    OwnerUserRefIdsForEntitiesService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    todo_link,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def test_each_entity_maps_to_its_owner(world: World) -> None:
    """Not to who it is shared with, and not at all if no one owns it."""
    bob = await another_user(world)
    anns = await a_todo(world, "Ann's")
    bobs = await a_todo(world, "Bob's", as_user=bob)
    await invite(world, anns, bob, level=AccessLevel.WRITER)

    async with world.uow() as uow:
        owners = await OwnerUserRefIdsForEntitiesService().do_it(
            uow, [anns, bobs, todo_link(EntityId("404"))]
        )

    assert owners == {anns.ref_id: world.user_ref_id, bobs.ref_id: bob}


async def test_no_entities_have_no_owners(world: World) -> None:
    """Without asking the storage."""
    async with world.uow() as uow:
        assert await OwnerUserRefIdsForEntitiesService().do_it(uow, []) == {}
