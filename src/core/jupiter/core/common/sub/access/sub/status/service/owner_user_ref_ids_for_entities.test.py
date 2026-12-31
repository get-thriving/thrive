"""Tests for finding who owns entities."""

import pytest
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
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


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


async def test_entities_of_several_kinds_are_not_told_apart_by_ref_id(
    world: World,
) -> None:
    """A todo and a chore may have the same id."""
    anns = await a_todo(world, "Ann's")
    a_chore_like_it = EntityLink.std(NamedEntityTag.CHORE.value, anns.ref_id)

    async with world.uow() as uow:
        with pytest.raises(ValueError, match="several kinds"):
            await OwnerUserRefIdsForEntitiesService().do_it(
                uow, [anns, a_chore_like_it]
            )


async def test_by_link_tells_entities_of_several_kinds_apart(world: World) -> None:
    """The chore with the todo's id is not owned by the todo's owner."""
    anns = await a_todo(world, "Ann's")
    a_chore_like_it = EntityLink.std(NamedEntityTag.CHORE.value, anns.ref_id)

    async with world.uow() as uow:
        owners = await OwnerUserRefIdsForEntitiesService().by_link(
            uow, [anns, a_chore_like_it]
        )

    assert owners == {anns: world.user_ref_id}


async def test_by_link_of_no_entities_has_no_owners(world: World) -> None:
    """Without asking the storage."""
    async with world.uow() as uow:
        assert await OwnerUserRefIdsForEntitiesService().by_link(uow, []) == {}
