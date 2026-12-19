"""What every repository of published entities does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.sub.entity.root import (
    PublishEntity,
    PublishEntityAlreadyExistsError,
    PublishEntityRepository,
)
from jupiter.core.common.sub.publish.testing.builders import publish_domain_ref_id
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import EntityNotFoundError

_CHORE_1 = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("1"))
_CHORE_2 = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("2"))
_HABIT_1 = EntityLink.std(NamedEntityTag.HABIT.value, EntityId("1"))


async def repository_is(world: World, publish_entity_repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(PublishEntityRepository), publish_entity_repository)


async def _store(
    world: World, owner: EntityLink, *, archived: bool = False
) -> PublishEntity:
    ctx = world.domain_context()
    async with world.uow() as uow:
        entity = await uow.get_for(PublishEntity).create(
            PublishEntity.new_publish_entity(
                ctx, await publish_domain_ref_id(world), owner
            )
        )
        if archived:
            entity = await uow.get_for(PublishEntity).save(
                entity.mark_archived(ctx, JupiterArchivalReason.USER)
            )
    return entity


async def a_published_entity_is_loaded_by_its_owner(world: World) -> None:
    """Archived ones only when asked for."""
    live = await _store(world, _CHORE_1)
    archived = await _store(world, _CHORE_2, archived=True)

    async with world.uow() as uow:
        repository = uow.get(PublishEntityRepository)
        found = await repository.load_optional_for_owner(_CHORE_1)
        assert found is not None
        assert found.ref_id == live.ref_id
        assert await repository.load_optional_for_owner(_HABIT_1) is None
        assert await repository.load_optional_for_owner(_CHORE_2) is None
        found = await repository.load_optional_for_owner(_CHORE_2, allow_archived=True)
        assert found is not None
        assert found.ref_id == archived.ref_id


async def a_published_entity_is_loaded_by_its_external_id(world: World) -> None:
    """Which is how the public pages find it."""
    live = await _store(world, _CHORE_1)
    archived = await _store(world, _CHORE_2, archived=True)

    async with world.uow() as uow:
        repository = uow.get(PublishEntityRepository)
        found = await repository.load_by_external_id(live.external_id)
        assert found.ref_id == live.ref_id
        with pytest.raises(EntityNotFoundError):
            await repository.load_by_external_id(archived.external_id)
        found = await repository.load_by_external_id(
            archived.external_id, allow_archived=True
        )
        assert found.ref_id == archived.ref_id
        with pytest.raises(EntityNotFoundError):
            await repository.load_by_external_id(PublishExternalId.new_external_id())


async def an_entity_is_published_once(world: World) -> None:
    """A second publish entity for the same owner is refused."""
    await _store(world, _CHORE_1)

    with pytest.raises(PublishEntityAlreadyExistsError):
        await _store(world, _CHORE_1)
