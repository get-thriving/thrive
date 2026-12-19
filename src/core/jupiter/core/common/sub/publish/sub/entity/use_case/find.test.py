"""Tests for finding the published entities of a workspace."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.sub.entity.use_case.find import (
    PublishEntityFindArgs,
    PublishEntityFindUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    ref_ids: list[EntityId] | None = None,
) -> set[EntityId]:
    result = await world.execute(
        PublishEntityFindUseCase,
        PublishEntityFindArgs(allow_archived=allow_archived, filter_ref_ids=ref_ids),
    )
    return {entity.ref_id for entity in result.publish_entities}


async def test_the_published_entities_of_the_workspace_are_found(world: World) -> None:
    """All of them, or some by their ids."""
    first = await publish_entity(world)
    second = await publish_entity(world, activate=True)

    assert await _find(world) == {first.ref_id, second.ref_id}
    assert await _find(world, ref_ids=[second.ref_id]) == {second.ref_id}
    assert await _find(world, ref_ids=[]) == {first.ref_id, second.ref_id}


async def test_archived_ones_are_found_only_when_asked_for(world: World) -> None:
    """They are left out by default."""
    entity = await publish_entity(world)
    async with world.uow() as uow:
        await uow.get_for(PublishEntity).save(
            entity.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert await _find(world) == set()
    assert await _find(world, allow_archived=True) == {entity.ref_id}
