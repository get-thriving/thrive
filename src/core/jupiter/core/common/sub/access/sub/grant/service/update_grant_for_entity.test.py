"""Tests for changing the level of a grant and the access that came of it."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.remove_grant_for_entity import (
    RemoveGrantForEntityService,
)
from jupiter.core.common.sub.access.sub.grant.service.update_grant_for_entity import (
    UpdateGrantForEntityService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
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


async def _update(
    world: World, acting: EntityId, grant_ref_id: EntityId, level: AccessLevel
) -> None:
    async with world.uow() as uow:
        await UpdateGrantForEntityService(concept_registry()).do_it(
            world.domain_context(), uow, acting, grant_ref_id, level
        )


async def test_the_owner_changes_the_level_of_a_grant(world: World) -> None:
    """And of the access it gives, inherited or not."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    stream = EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    event_link = EntityLink.std(
        NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id
    )
    await invite(world, stream, bob)
    grant = await the_grant_of(world, stream, bob)

    await _update(world, world.user_ref_id, grant.ref_id, AccessLevel.WRITER)

    on_stream = await status_of(world, stream, bob)
    on_event = await status_of(world, event_link, bob)
    assert (await the_grant_of(world, stream, bob)).access_level == AccessLevel.WRITER
    assert on_stream is not None
    assert on_event is not None
    assert (on_stream.access_level, on_stream.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
    assert (on_event.access_level, on_event.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )


async def test_the_same_level_changes_nothing(world: World) -> None:
    """The grant keeps its version."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    await _update(world, world.user_ref_id, grant.ref_id, AccessLevel.READER)

    assert (await the_grant_of(world, todo, bob)).version == grant.version


async def test_no_one_is_made_an_owner(world: World) -> None:
    """There is one owner, the maker."""
    with pytest.raises(InputValidationError, match="reader, commenter, or writer"):
        await _update(world, world.user_ref_id, EntityId("1"), AccessLevel.OWNER)


async def test_only_the_owner_changes_a_grant(world: World) -> None:
    """Not the user granted."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, bob, grant.ref_id, AccessLevel.WRITER)


async def test_the_owners_grant_does_not_change(world: World) -> None:
    """An entity always has its owner."""
    todo = await a_todo(world)
    grant = await the_grant_of(world, todo, world.user_ref_id)

    with pytest.raises(InputValidationError, match="owner's access grant"):
        await _update(world, world.user_ref_id, grant.ref_id, AccessLevel.READER)


async def test_a_grant_on_what_is_not_shared_is_refused(world: World) -> None:
    """Such as an email task."""
    bob = await another_user(world)
    grant = await store_grant(
        world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")), bob
    )

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _update(world, world.user_ref_id, grant.ref_id, AccessLevel.WRITER)


async def test_a_revoked_grant_cannot_be_changed(world: World) -> None:
    """The owner is told it is removed."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)
    async with world.uow() as uow:
        await RemoveGrantForEntityService(concept_registry()).do_it(
            world.domain_context(), uow, world.user_ref_id, grant.ref_id
        )

    with pytest.raises(InputValidationError, match="already removed"):
        await _update(world, world.user_ref_id, grant.ref_id, AccessLevel.WRITER)
