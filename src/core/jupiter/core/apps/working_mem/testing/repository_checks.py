"""What the working memory repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.working_mem.root import WorkingMem, WorkingMemRepository
from jupiter.core.apps.working_mem.testing.builders import (
    store_working_mem,
    the_collection,
    the_working_mem,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityAlreadyExistsError


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(WorkingMemRepository), repository)


async def the_working_mem_signing_up_made_is_loaded(world: World) -> None:
    """Each workspace has one from the start."""
    collection = await the_collection(world)

    working_mem = await the_working_mem(world)

    assert working_mem.working_mem_collection.ref_id == collection.ref_id
    assert not working_mem.archived


async def a_second_working_mem_is_refused(world: World) -> None:
    """A collection has just the one, and it stays."""
    first = await the_working_mem(world)
    world.time.advance(days=1)

    with pytest.raises(EntityAlreadyExistsError):
        await store_working_mem(world, world.time.get_current_time())

    assert await the_working_mem(world) == first


async def an_archived_working_mem_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise there is none to load."""
    collection = await the_collection(world)
    working_mem = await the_working_mem(world)
    async with world.uow() as uow:
        archived = await uow.get_for(WorkingMem).save(
            working_mem.mark_archived(
                world.domain_context(), JupiterArchivalReason.USER
            )
        )

    async with world.uow() as uow:
        repository = uow.get(WorkingMemRepository)
        with pytest.raises(Exception, match="does not exist"):
            await repository.load_the_working_mem(collection.ref_id)
        loaded = await repository.load_the_working_mem(
            collection.ref_id, allow_archived=True
        )

    assert loaded == archived


async def an_unknown_collection_has_no_working_mem(world: World) -> None:
    """Loading it fails."""
    async with world.uow() as uow:
        with pytest.raises(Exception, match="999 does not exist"):
            await uow.get(WorkingMemRepository).load_the_working_mem(EntityId("999"))
