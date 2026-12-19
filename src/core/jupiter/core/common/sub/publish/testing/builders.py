"""Builders for published entities, in a `World`."""

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.common.sub.publish.root import PublishDomain
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.sub.entity.use_case.activate import (
    PublishEntityActivateArgs,
    PublishEntityActivateUseCase,
)
from jupiter.core.common.sub.publish.sub.entity.use_case.create import (
    PublishEntityCreateArgs,
    PublishEntityCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def a_chore(world: World, *, as_user: EntityId | None = None) -> EntityLink:
    """The link to a new chore, which can be published."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id)


async def publish_entity(
    world: World,
    owner: EntityLink | None = None,
    *,
    activate: bool = False,
    as_user: EntityId | None = None,
) -> PublishEntity:
    """A draft for publishing an entity (a new chore by default), or a live one."""
    owner = owner or await a_chore(world, as_user=as_user)
    result = await world.execute(
        PublishEntityCreateUseCase,
        PublishEntityCreateArgs(owner=owner),
        as_user=as_user,
    )
    entity = result.new_publish_entity
    if activate:
        await world.execute(
            PublishEntityActivateUseCase,
            PublishEntityActivateArgs(ref_id=entity.ref_id),
            as_user=as_user,
        )
        async with world.uow() as uow:
            entity = await uow.get_for(PublishEntity).load_by_id(entity.ref_id)
    return entity


async def publish_domain_ref_id(world: World) -> EntityId:
    """The id of the published entities of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(PublishDomain).load_by_parent(world.workspace_ref_id)
    return domain.ref_id
