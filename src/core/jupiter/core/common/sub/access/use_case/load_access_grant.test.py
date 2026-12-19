"""Tests for loading a grant, for the owner or for the user granted."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    store_grant,
    store_status,
    the_grant_of,
    todo_link,
)
from jupiter.core.common.sub.access.use_case.load_access_grant import (
    LoadAccessGrantArgs,
    LoadAccessGrantResult,
    LoadAccessGrantUseCase,
)
from jupiter.core.common.sub.access.use_case.remove_grant_for_entity import (
    RemoveGrantForEntityArgs,
    RemoveGrantForEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    allow_archived: bool | None = None,
) -> LoadAccessGrantResult:
    return await world.execute(
        LoadAccessGrantUseCase,
        LoadAccessGrantArgs(ref_id=ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_the_owner_loads_it_to_change_or_revoke(world: World) -> None:
    """With the entity and both users."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    result = await _load(world, grant.ref_id)

    assert result.access_grant.ref_id == grant.ref_id
    assert result.entity.ref_id == todo.ref_id
    assert result.owner.ref_id == world.user_ref_id
    assert result.grantee.ref_id == bob
    assert (result.can_update, result.can_revoke, result.can_forget) == (
        True,
        True,
        False,
    )


async def test_the_user_granted_loads_it_to_give_it_up(world: World) -> None:
    """Nothing else."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    result = await _load(world, grant.ref_id, as_user=bob)

    assert (result.can_update, result.can_revoke, result.can_forget) == (
        False,
        False,
        True,
    )


async def test_a_revoked_grant_is_loaded_when_asked_for_but_does_nothing(
    world: World,
) -> None:
    """It is history."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)
    await world.execute(
        RemoveGrantForEntityUseCase,
        RemoveGrantForEntityArgs(
            entity_type=NamedEntityTag.TODO_TASK,
            entity_ref_id=todo.ref_id,
            access_grant_ref_id=grant.ref_id,
        ),
    )

    result = await _load(world, grant.ref_id, allow_archived=True)

    assert result.access_grant.archived
    assert (result.can_update, result.can_revoke, result.can_forget) == (
        False,
        False,
        False,
    )
    with pytest.raises(EntityNotFoundError):
        await _load(world, grant.ref_id)


async def test_no_one_else_finds_it(world: World) -> None:
    """Not even another user it is shared with."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, cat, level=AccessLevel.WRITER)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(EntityNotFoundError):
        await _load(world, grant.ref_id, as_user=cat)


async def test_the_owners_own_grant_is_not_found(world: World) -> None:
    """It is not a share."""
    todo = await a_todo(world)
    grant = await the_grant_of(world, todo, world.user_ref_id)

    with pytest.raises(EntityNotFoundError):
        await _load(world, grant.ref_id)


@pytest.mark.parametrize(
    "entity",
    [
        # Something that cannot be shared.
        EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
        # A todo no one owns, which is not there.
        todo_link(EntityId("404")),
    ],
)
async def test_a_grant_on_what_is_not_a_share_is_not_found(
    world: World, entity: EntityLink
) -> None:
    """Rather than shown half."""
    grant = await store_grant(world, entity, world.user_ref_id)

    with pytest.raises(EntityNotFoundError):
        await _load(world, grant.ref_id)


async def test_a_grant_on_an_entity_that_is_gone_is_not_found(
    world: World,
) -> None:
    """Even with an owner on record."""
    bob = await another_user(world)
    todo = todo_link(EntityId("404"))
    owner_grant = await store_grant(world, todo, world.user_ref_id, AccessLevel.OWNER)
    await store_status(
        world, todo, world.user_ref_id, owner_grant.ref_id, AccessLevel.OWNER
    )
    grant = await store_grant(world, todo, bob)

    with pytest.raises(EntityNotFoundError):
        await _load(world, grant.ref_id)
