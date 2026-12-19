"""Tests for finding who can read an entity."""

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.service.reader_user_ref_ids_for_entity import (
    ReaderUserRefIdsForEntityService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.testing.world import World


async def test_everyone_with_access_can_read(world: World) -> None:
    """The owner and every user it is shared with, at any level."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    await another_user(world, "Dan", "dan@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.READER)
    await invite(world, todo, cat, level=AccessLevel.COMMENTER)

    async with world.uow() as uow:
        readers = await ReaderUserRefIdsForEntityService().do_it(uow, todo)

    assert set(readers) == {world.user_ref_id, bob, cat}
