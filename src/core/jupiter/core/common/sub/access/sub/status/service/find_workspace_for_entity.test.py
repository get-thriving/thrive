"""Tests for finding the workspace an entity is in."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.grant.root import AccessGrant
from jupiter.core.common.sub.access.sub.status.service.find_workspace_for_entity import (
    FindWorkspaceForEntityService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    the_grant_of,
)
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.errors import InputValidationError


async def test_an_entity_is_in_the_workspace_up_its_parents(world: World) -> None:
    """Its user's."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    anns = await a_todo(world, "Ann's")
    bobs = await a_todo(world, "Bob's", as_user=bob)
    service = FindWorkspaceForEntityService(concept_registry())

    async with world.uow() as uow:
        anns_workspace = await service.do_it(
            uow, await uow.get_for(TodoTask).load_by_id(anns.ref_id)
        )
        bobs_found = await service.do_it(
            uow, await uow.get_for(TodoTask).load_by_id(bobs.ref_id)
        )

    assert anns_workspace == world.workspace_ref_id
    assert bobs_found == bobs_workspace


async def test_an_entity_outside_of_a_workspace_has_none(world: World) -> None:
    """A grant is in the access domain."""
    todo = await a_todo(world)
    grant = await the_grant_of(world, todo, world.user_ref_id)

    async with world.uow() as uow:
        loaded = await uow.get_for(AccessGrant).load_by_id(grant.ref_id)
        with pytest.raises(InputValidationError, match="rather than a workspace"):
            await FindWorkspaceForEntityService(concept_registry()).do_it(uow, loaded)
