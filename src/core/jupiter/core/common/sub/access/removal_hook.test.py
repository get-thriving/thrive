"""Tests for removing the access of a removed entity."""

from jupiter.core.apps.prm.sub.person.use_case.remove import (
    PersonRemoveArgs,
    PersonRemoveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    occasion_link,
    person_link,
)
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.access.removal_hook import AccessRemovalHook
from jupiter.core.common.sub.access.sub.grant.root import AccessGrantRepository
from jupiter.core.common.sub.access.sub.invite.root import AccessInviteRepository
from jupiter.core.common.sub.access.sub.request.root import AccessRequestRepository
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    request_access,
    status_of,
    the_grant_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink


async def _access_rows(world: World, entity: EntityLink) -> dict[str, int]:
    """How many grants, statuses, invites and requests there are on an entity."""
    async with world.uow() as uow:
        grants = await uow.get(AccessGrantRepository).find_all_for_entity(
            entity, allow_archived=True
        )
        statuses = await uow.get(AccessStatusRepository).find_all_for_entity(entity)
        invites = await uow.get(AccessInviteRepository).find_all_for_grants(
            [grant.ref_id for grant in grants], allow_archived=True
        )
        requests = await uow.get(AccessRequestRepository).find_all_for_entity(
            entity, allow_archived=True
        )
    return {
        "grants": len(grants),
        "statuses": len(statuses),
        "invites": len(invites),
        "requests": len(requests),
    }


_NONE = {"grants": 0, "statuses": 0, "invites": 0, "requests": 0}


async def test_a_removed_entity_takes_its_access_with_it(world: World) -> None:
    """The owner's and the invitees' grants, statuses and invites, and the requests."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob)
    await request_access(world, todo, as_user=carol)
    assert await _access_rows(world, todo) == {
        "grants": 2,
        "statuses": 2,
        "invites": 1,
        "requests": 1,
    }

    async with world.uow() as uow:
        await uow.get_for(TodoTask).remove(world.domain_context(), todo.ref_id)

    assert await _access_rows(world, todo) == _NONE


async def test_other_entities_keep_theirs(world: World) -> None:
    """Only the removed entity's rows go."""
    bob = await another_user(world)
    kept = await a_todo(world, "Keep me")
    gone = await a_todo(world, "Remove me")
    await invite(world, kept, bob)
    await invite(world, gone, bob)

    async with world.uow() as uow:
        await uow.get_for(TodoTask).remove(world.domain_context(), gone.ref_id)

    assert await _access_rows(world, kept) == {
        "grants": 2,
        "statuses": 2,
        "invites": 1,
        "requests": 0,
    }
    assert await status_of(world, kept, bob) is not None


async def test_children_removed_with_their_parent_lose_theirs_too(
    world: World,
) -> None:
    """A person's occasions had the person's access, and lose it with them."""
    bob = await another_user(world)
    person = await a_person(world)
    occasion = await an_occasion(world, person)
    await invite(world, person_link(person), bob)
    assert await status_of(world, occasion_link(occasion), bob) is not None

    await world.execute(PersonRemoveUseCase, PersonRemoveArgs(ref_id=person.ref_id))

    assert await _access_rows(world, person_link(person)) == _NONE
    assert await _access_rows(world, occasion_link(occasion)) == _NONE


async def test_the_access_rows_themselves_are_not_followed(world: World) -> None:
    """A grant is no entity anyone has access to, so its removal touches nothing."""
    todo = await a_todo(world)
    grant = await the_grant_of(world, todo, world.user_ref_id)

    async with world.uow() as uow:
        await AccessRemovalHook().entity_removed(world.domain_context(), uow, grant)

    assert await _access_rows(world, todo) == {
        "grants": 1,
        "statuses": 1,
        "invites": 0,
        "requests": 0,
    }
