"""Tests for revoking a grant and the access that came of it."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.remove_grant_for_entity import (
    RemoveGrantForEntityService,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    invites_for,
    status_of,
    store_grant,
    the_grant_of,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, acting: EntityId, grant_ref_id: EntityId) -> None:
    async with world.uow() as uow:
        await RemoveGrantForEntityService(concept_registry()).do_it(
            world.domain_context(), uow, acting, grant_ref_id
        )


async def test_the_owner_revokes_a_grant(world: World) -> None:
    """It is archived with its invite, and the access it gave is gone."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    await _remove(world, world.user_ref_id, grant.ref_id)

    archived = await the_grant_of(world, todo, bob, allow_archived=True)
    assert archived.archived
    assert await invites_for(world, grant.ref_id) == []
    assert len(await invites_for(world, grant.ref_id, allow_archived=True)) == 1
    assert await status_of(world, todo, bob) is None


async def test_the_inherited_access_goes_too(world: World) -> None:
    """To what the entity holds."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    stream = EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    await invite(world, stream, bob)
    grant = await the_grant_of(world, stream, bob)

    await _remove(world, world.user_ref_id, grant.ref_id)

    event_link = EntityLink.std(
        NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id
    )
    assert await status_of(world, event_link, bob) is None


async def test_the_user_granted_gives_it_up(world: World) -> None:
    """Without owning the entity."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    await _remove(world, bob, grant.ref_id)

    assert await status_of(world, todo, bob) is None


async def test_no_one_else_revokes_it(world: World) -> None:
    """Not even another user it is shared with."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, cat, level=AccessLevel.WRITER)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, cat, grant.ref_id)


async def test_the_owners_grant_stays(world: World) -> None:
    """An entity always has its owner."""
    todo = await a_todo(world)
    grant = await the_grant_of(world, todo, world.user_ref_id)

    with pytest.raises(InputValidationError, match="owner's access grant"):
        await _remove(world, world.user_ref_id, grant.ref_id)


async def test_a_revoked_grant_is_not_revoked_again(world: World) -> None:
    """It is not found."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)
    await _remove(world, world.user_ref_id, grant.ref_id)

    with pytest.raises(EntityNotFoundError):
        await _remove(world, world.user_ref_id, grant.ref_id)


async def test_a_grant_on_what_is_not_shared_is_refused(world: World) -> None:
    """Such as an email task."""
    bob = await another_user(world)
    grant = await store_grant(
        world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")), bob
    )

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _remove(world, bob, grant.ref_id)
