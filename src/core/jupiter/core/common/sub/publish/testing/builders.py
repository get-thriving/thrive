"""Builders for published entities, in a `World`."""

from collections.abc import Awaitable, Callable

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.common.sub.access.testing.builders import another_user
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


async def published_from_another_workspace(
    world: World, make_owner: Callable[[EntityId], Awaitable[EntityLink]]
) -> PublishEntity:
    """A live publish entity of the world's workspace, for another workspace's entity.

    No use case makes one: a user publishes only what they own. It is written to
    the repository, to check that loading a published entity refuses it.
    `make_owner` makes the entity, as the user it is given.
    """
    owner = await make_owner(await another_user(world))
    async with world.uow() as uow:
        entity = PublishEntity.new_publish_entity(
            world.domain_context(), await publish_domain_ref_id(world), owner
        ).activate(world.domain_context())
        return await uow.get_for(PublishEntity).create(entity)
