"""Tests for sharing an entity with other users."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    invites_for,
    status_of,
    the_grant_of,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def test_the_owner_shares_with_users_at_a_level(world: World) -> None:
    """Each gets a grant, the access, and an invite to tell them of it."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)

    invited = await invite(world, todo, bob, cat, level=AccessLevel.WRITER)

    assert set(invited) == {bob, cat}
    for user in (bob, cat):
        grant = await the_grant_of(world, todo, user)
        status = await status_of(world, todo, user)
        assert grant.access_level == AccessLevel.WRITER
        assert status is not None
        assert status.access_level == AccessLevel.WRITER
        assert len(await invites_for(world, grant.ref_id)) == 1


async def test_sharing_again_changes_the_level_and_keeps_one_invite(
    world: World,
) -> None:
    """The grant and the invite are the same ones."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)

    await invite(world, todo, bob, level=AccessLevel.COMMENTER)

    grant = await the_grant_of(world, todo, bob)
    assert grant.access_level == AccessLevel.COMMENTER
    assert len(await invites_for(world, grant.ref_id)) == 1


async def test_the_owner_is_not_invited(world: World) -> None:
    """They own it already."""
    bob = await another_user(world)
    todo = await a_todo(world)

    invited = await invite(world, todo, bob, world.user_ref_id)

    assert invited == [bob]


async def test_someone_must_be_invited(world: World) -> None:
    """At least one user."""
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="at least one user"):
        await invite(world, todo)


async def test_no_one_is_invited_to_own_it(world: World) -> None:
    """An entity has one owner."""
    bob = await another_user(world)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="reader, commenter, or writer"):
        await invite(world, todo, bob, level=AccessLevel.OWNER)


async def test_only_what_can_be_shared_is(world: World) -> None:
    """Not an email task, say."""
    bob = await another_user(world)

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await invite(
            world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")), bob
        )


async def test_only_the_owner_shares(world: World) -> None:
    """Not a writer it is shared with."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await invite(world, todo, cat, as_user=bob)
