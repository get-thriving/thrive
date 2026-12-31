"""Tests for checking a user's access to the entity a support record is about."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.sub.status.service.check_owner_link_for_acl import (
    CheckOwnerLinkForAclService,
)
from jupiter.core.common.sub.access.testing.builders import a_todo, invite
from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES
from jupiter.core.common.sub.notes.testing.builders import working_mem_note_of
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _check(
    world: World,
    owner: EntityLink,
    user: EntityId,
    workspace: EntityId,
    *,
    allowed: frozenset[str] = ALLOWED_NOTE_OWNER_TYPES,
    require_in_caller_workspace: bool = False,
) -> EntityId:
    async with world.uow() as uow:
        return await CheckOwnerLinkForAclService(concept_registry()).do_it(
            uow,
            owner,
            user,
            workspace,
            AccessLevel.READER,
            allowed,
            require_in_caller_workspace=require_in_caller_workspace,
        )


async def test_the_owner_of_a_shared_entity_passes(world: World) -> None:
    """And learns the workspace it is in."""
    todo = await a_todo(world)

    found = await _check(world, todo, world.user_ref_id, world.workspace_ref_id)

    assert found == world.workspace_ref_id


async def test_a_user_it_is_shared_with_passes_from_another_workspace(
    world: World,
) -> None:
    """Unless it must be in their own workspace."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    todo = await a_todo(world)
    await invite(world, todo, bob)

    found = await _check(world, todo, bob, bobs_workspace)

    assert found == world.workspace_ref_id
    with pytest.raises(UserNotAllowedAccessToEntityError, match="does not belong"):
        await _check(world, todo, bob, bobs_workspace, require_in_caller_workspace=True)


async def test_a_user_it_is_not_shared_with_is_refused(world: World) -> None:
    """Whatever their workspace."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    todo = await a_todo(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _check(world, todo, bob, bobs_workspace)


async def test_an_entity_that_is_not_shared_must_be_in_the_workspace(
    world: World,
) -> None:
    """Like the working memory, which belongs to its workspace alone."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    working_mem = (await working_mem_note_of(world)).owner

    found = await _check(world, working_mem, world.user_ref_id, world.workspace_ref_id)

    assert found == world.workspace_ref_id
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _check(world, working_mem, bob, bobs_workspace)


async def test_an_owner_of_a_type_not_allowed_is_refused(world: World) -> None:
    """By the support record's own list."""
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="Invalid owner entity type"):
        await _check(
            world,
            todo,
            world.user_ref_id,
            world.workspace_ref_id,
            allowed=frozenset({NamedEntityTag.HABIT.value}),
        )


async def test_an_owner_of_an_unknown_type_is_refused(world: World) -> None:
    """Even when the list allows it."""
    with pytest.raises(InputValidationError, match="Unknown entity type"):
        await _check(
            world,
            EntityLink.std("Nonsense", EntityId("1")),
            world.user_ref_id,
            world.workspace_ref_id,
            allowed=frozenset({"Nonsense"}),
        )


async def test_an_owner_that_cannot_own_records_is_refused(world: World) -> None:
    """A workspace, say."""
    with pytest.raises(InputValidationError, match="cannot own a support record"):
        await _check(
            world,
            EntityLink.std("Workspace", world.workspace_ref_id),
            world.user_ref_id,
            world.workspace_ref_id,
            allowed=frozenset({"Workspace"}),
        )
