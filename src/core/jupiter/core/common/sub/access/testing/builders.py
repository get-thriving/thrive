"""Builders for access control: other users, shared entities, invites, requests."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.root import AccessDomainRepository
from jupiter.core.common.sub.access.sub.grant.principal_type import PrincipalType
from jupiter.core.common.sub.access.sub.grant.root import (
    AccessGrant,
    AccessGrantRepository,
)
from jupiter.core.common.sub.access.sub.invite.root import (
    AccessInvite,
    AccessInviteRepository,
)
from jupiter.core.common.sub.access.sub.request.root import (
    AccessRequest,
    AccessRequestRepository,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.core.common.sub.access.use_case.invite_users_to_entity import (
    InviteUsersToEntityArgs,
    InviteUsersToEntityUseCase,
)
from jupiter.core.common.sub.access.use_case.request_access_to_entity import (
    RequestAccessToEntityArgs,
    RequestAccessToEntityUseCase,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.entity import CrownEntity


async def another_user(
    world: World, name: str = "Bob", email: str = "bob@example.com"
) -> EntityId:
    """A user of their own, with a workspace of their own, besides the world's."""
    user_ref_id, _ = await world.sign_up(EmailAddress(email), name=name)
    return user_ref_id


async def workspace_of(world: World, user_ref_id: EntityId) -> EntityId:
    """The workspace a user works in."""
    async with world.uow() as uow:
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user_ref_id)
    return link.workspace_ref_id


def link_to(entity: CrownEntity) -> EntityLink:
    """The link to an entity."""
    return EntityLink.std(entity.__class__.__name__, entity.ref_id)


def todo_link(ref_id: EntityId) -> EntityLink:
    """The link to a todo."""
    return EntityLink.std(NamedEntityTag.TODO_TASK.value, ref_id)


async def a_todo(
    world: World, name: str = "Buy milk", *, as_user: EntityId | None = None
) -> EntityLink:
    """A new todo of a user, who owns it, as a link."""
    task = await a_todo_task(world, name, as_user=as_user)
    return todo_link(task.owner.ref_id)


async def invite(
    world: World,
    entity: EntityLink,
    *user_ref_ids: EntityId,
    level: AccessLevel = AccessLevel.READER,
    as_user: EntityId | None = None,
) -> list[EntityId]:
    """Share an entity with users, the way its owner does."""
    result = await world.execute(
        InviteUsersToEntityUseCase,
        InviteUsersToEntityArgs(
            entity_type=NamedEntityTag(entity.the_type),
            entity_ref_id=entity.ref_id,
            user_ref_ids=set(user_ref_ids),
            access_level=level,
        ),
        as_user=as_user,
    )
    return result.invited_user_ref_ids


async def request_access(
    world: World,
    entity: EntityLink,
    *,
    level: AccessLevel = AccessLevel.READER,
    as_user: EntityId | None = None,
) -> EntityId:
    """Ask the owner of an entity for access to it, and give the request's id."""
    result = await world.execute(
        RequestAccessToEntityUseCase,
        RequestAccessToEntityArgs(
            entity_type=NamedEntityTag(entity.the_type),
            entity_ref_id=entity.ref_id,
            access_level=level,
        ),
        as_user=as_user,
    )
    return result.access_request_ref_id


async def access_domain_ref_id(world: World) -> EntityId:
    """The id of the one access domain."""
    async with world.uow() as uow:
        domain = await uow.get(AccessDomainRepository).load_the_access_domain()
    return domain.ref_id


async def grant_of(
    world: World,
    entity: EntityLink,
    user_ref_id: EntityId,
    *,
    allow_archived: bool = False,
) -> AccessGrant | None:
    """The grant a user has on an entity itself, if any."""
    async with world.uow() as uow:
        grants = await uow.get(AccessGrantRepository).find_all_for_entity(
            entity, allow_archived=allow_archived
        )
    return next((grant for grant in grants if grant.user_ref_id == user_ref_id), None)


async def the_grant_of(
    world: World,
    entity: EntityLink,
    user_ref_id: EntityId,
    *,
    allow_archived: bool = False,
) -> AccessGrant:
    """The grant a user has on an entity itself, which must be there."""
    grant = await grant_of(world, entity, user_ref_id, allow_archived=allow_archived)
    assert grant is not None
    return grant


async def status_of(
    world: World, entity: EntityLink, user_ref_id: EntityId
) -> AccessStatus | None:
    """The access a user has to an entity, if any, however they got it."""
    async with world.uow() as uow:
        return await uow.get(AccessStatusRepository).load_optional_for_entity_and_user(
            entity, user_ref_id
        )


async def drop_status(world: World, entity: EntityLink, user_ref_id: EntityId) -> None:
    """Forget the access a user has to an entity, as if it was never worked out."""
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        status = await repository.load_optional_for_entity_and_user(entity, user_ref_id)
        assert status is not None
        await repository.remove(status.raw_key)


async def invites_for(
    world: World, grant_ref_id: EntityId, *, allow_archived: bool = False
) -> list[AccessInvite]:
    """The invites that tell a user about a grant."""
    async with world.uow() as uow:
        return await uow.get(AccessInviteRepository).find_all_for_grant(
            grant_ref_id, allow_archived=allow_archived
        )


async def the_invite_for(
    world: World, entity: EntityLink, user_ref_id: EntityId
) -> AccessInvite:
    """The one open invite that tells a user about their grant on an entity."""
    grant = await the_grant_of(world, entity, user_ref_id)
    (access_invite,) = await invites_for(world, grant.ref_id)
    return access_invite


async def load_request(world: World, ref_id: EntityId) -> AccessRequest:
    """An access request as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(AccessRequest).load_by_id(ref_id, allow_archived=True)


async def store_grant(
    world: World,
    entity: EntityLink,
    user_ref_id: EntityId,
    level: AccessLevel = AccessLevel.READER,
    *,
    archival_reason: JupiterArchivalReason | None = None,
) -> AccessGrant:
    """A grant stored as is, with no status or entity behind it."""
    domain_ref_id = await access_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        grant = await uow.get(AccessGrantRepository).upsert(
            AccessGrant.new_access_grant(
                ctx, domain_ref_id, entity, PrincipalType.USER, user_ref_id, level
            )
        )
        if archival_reason is not None:
            grant = await uow.get_for(AccessGrant).save(
                grant.mark_archived(ctx, archival_reason)
            )
    return grant


async def store_request(
    world: World,
    entity: EntityLink,
    user_ref_id: EntityId,
    level: AccessLevel = AccessLevel.READER,
    *,
    archival_reason: JupiterArchivalReason | None = None,
) -> AccessRequest:
    """A request stored as is, with no entity behind it."""
    domain_ref_id = await access_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        request = await uow.get(AccessRequestRepository).upsert(
            AccessRequest.new_access_request(
                ctx, domain_ref_id, entity, PrincipalType.USER, user_ref_id, level
            )
        )
        if archival_reason is not None:
            request = await uow.get_for(AccessRequest).save(
                request.mark_archived(ctx, archival_reason)
            )
    return request


async def store_invite(
    world: World,
    grant_ref_id: EntityId,
    *,
    archival_reason: JupiterArchivalReason | None = None,
) -> AccessInvite:
    """An invite to a grant stored as is."""
    domain_ref_id = await access_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        access_invite = await uow.get(AccessInviteRepository).upsert(
            AccessInvite.new_access_invite(ctx, domain_ref_id, grant_ref_id)
        )
        if archival_reason is not None:
            access_invite = await uow.get_for(AccessInvite).save(
                access_invite.mark_archived(ctx, archival_reason)
            )
    return access_invite


async def store_status(
    world: World,
    entity: EntityLink,
    user_ref_id: EntityId,
    grant_ref_id: EntityId,
    level: AccessLevel = AccessLevel.READER,
    reason: AccessStatusReason = AccessStatusReason.GRANT,
) -> AccessStatus:
    """An access status stored as is, for a grant."""
    domain_ref_id = await access_domain_ref_id(world)
    async with world.uow() as uow:
        return await uow.get(AccessStatusRepository).upsert(
            AccessStatus.new_access_status(
                world.domain_context(),
                domain_ref_id,
                entity,
                user_ref_id,
                level,
                reason,
                grant_ref_id,
            )
        )
