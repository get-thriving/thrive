"""What every repository of access control does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

from collections.abc import Iterable

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.root import (
    THE_ACCESS_DOMAIN_REF_ID,
    AccessDomainNotFoundError,
    AccessDomainRepository,
)
from jupiter.core.common.sub.access.sub.grant.root import AccessGrantRepository
from jupiter.core.common.sub.access.sub.invite.root import AccessInviteRepository
from jupiter.core.common.sub.access.sub.request.root import AccessRequestRepository
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.core.common.sub.access.testing.builders import (
    access_domain_ref_id,
    store_grant,
    store_invite,
    store_request,
    store_status,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.entity import Entity
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from jupiter.framework.update_action import UpdateAction

_ANN = EntityId("101")
_BOB = EntityId("102")
_CAT = EntityId("103")


def _todo(ref_id: str) -> EntityLink:
    return EntityLink.std(NamedEntityTag.TODO_TASK.value, EntityId(ref_id))


def _habit(ref_id: str) -> EntityLink:
    return EntityLink.std(NamedEntityTag.HABIT.value, EntityId(ref_id))


def _ref_ids(things: Iterable[Entity]) -> set[EntityId]:
    return {thing.ref_id for thing in things}


async def repositories_are(
    world: World,
    domain_repository: type,
    grant_repository: type,
    request_repository: type,
    invite_repository: type,
    status_repository: type,
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(AccessDomainRepository), domain_repository)
        assert isinstance(uow.get(AccessGrantRepository), grant_repository)
        assert isinstance(uow.get(AccessRequestRepository), request_repository)
        assert isinstance(uow.get(AccessInviteRepository), invite_repository)
        assert isinstance(uow.get(AccessStatusRepository), status_repository)


async def the_access_domain_is_loaded(world: World) -> None:
    """There is always the one."""
    async with world.uow() as uow:
        domain = await uow.get(AccessDomainRepository).load_the_access_domain()

    assert domain.ref_id == THE_ACCESS_DOMAIN_REF_ID


async def an_archived_access_domain_is_not_loaded(world: World) -> None:
    """It is the one there is, so its being gone is a fault."""
    async with world.uow() as uow:
        domain = await uow.get(AccessDomainRepository).load_the_access_domain()
        await uow.get(AccessDomainRepository).save(
            domain.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        with pytest.raises(AccessDomainNotFoundError):
            await uow.get(AccessDomainRepository).load_the_access_domain()


async def grants_are_found_by_entity_and_by_user(world: World) -> None:
    """Archived ones only when asked for."""
    ann_on_1 = await store_grant(world, _todo("1"), _ANN, AccessLevel.OWNER)
    bob_on_1 = await store_grant(world, _todo("1"), _BOB)
    bob_on_2 = await store_grant(
        world, _todo("2"), _BOB, archival_reason=JupiterArchivalReason.USER
    )
    cat_on_3 = await store_grant(world, _habit("3"), _CAT)

    async with world.uow() as uow:
        repository = uow.get(AccessGrantRepository)
        on_1 = await repository.find_all_for_entity(_todo("1"))
        on_2 = await repository.find_all_for_entity(_todo("2"))
        on_2_archived = await repository.find_all_for_entity(
            _todo("2"), allow_archived=True
        )
        on_many = await repository.find_all_for_entities(
            [_todo("1"), _todo("2"), _habit("3")]
        )
        on_many_archived = await repository.find_all_for_entities(
            [_todo("2"), _habit("3")], allow_archived=True
        )
        on_none = await repository.find_all_for_entities([])
        of_bob = await repository.find_all_for_user(_BOB)
        of_bob_archived = await repository.find_all_for_user(_BOB, allow_archived=True)

    assert _ref_ids(on_1) == {ann_on_1.ref_id, bob_on_1.ref_id}
    assert on_2 == []
    assert _ref_ids(on_2_archived) == {bob_on_2.ref_id}
    assert _ref_ids(on_many) == {ann_on_1.ref_id, bob_on_1.ref_id, cat_on_3.ref_id}
    assert _ref_ids(on_many_archived) == {bob_on_2.ref_id, cat_on_3.ref_id}
    assert on_none == []
    assert _ref_ids(of_bob) == {bob_on_1.ref_id}
    assert _ref_ids(of_bob_archived) == {bob_on_1.ref_id, bob_on_2.ref_id}


async def shared_grants_leave_out_the_owners(world: World) -> None:
    """With a user, or on what a user owns."""
    await store_grant(world, _todo("1"), _ANN, AccessLevel.OWNER)
    bob_on_1 = await store_grant(world, _todo("1"), _BOB, AccessLevel.WRITER)
    cat_on_1 = await store_grant(
        world, _todo("1"), _CAT, archival_reason=JupiterArchivalReason.USER
    )
    await store_grant(world, _todo("2"), _BOB, AccessLevel.OWNER)
    ann_on_2 = await store_grant(world, _todo("2"), _ANN)
    await store_grant(world, _todo("3"), _CAT, AccessLevel.OWNER)
    await store_grant(world, _todo("3"), _BOB)

    async with world.uow() as uow:
        repository = uow.get(AccessGrantRepository)
        with_bob = await repository.find_all_shared_with_user(_BOB)
        with_ann = await repository.find_all_shared_with_user(_ANN)
        with_cat_archived = await repository.find_all_shared_with_user(
            _CAT, allow_archived=True
        )
        on_anns = await repository.find_all_shared_on_entities_owned_by(_ANN)
        on_anns_archived = await repository.find_all_shared_on_entities_owned_by(
            _ANN, allow_archived=True
        )
        on_bobs = await repository.find_all_shared_on_entities_owned_by(_BOB)

    assert {grant.entity for grant in with_bob} == {_todo("1"), _todo("3")}
    assert _ref_ids(with_ann) == {ann_on_2.ref_id}
    assert _ref_ids(with_cat_archived) == {cat_on_1.ref_id}
    assert _ref_ids(on_anns) == {bob_on_1.ref_id}
    assert _ref_ids(on_anns_archived) == {bob_on_1.ref_id, cat_on_1.ref_id}
    assert _ref_ids(on_bobs) == {ann_on_2.ref_id}


async def a_grant_is_upserted_by_entity_and_user(world: World) -> None:
    """Granting again changes the level of the grant there is."""
    first = await store_grant(world, _todo("1"), _BOB, AccessLevel.READER)
    again = await store_grant(world, _todo("1"), _BOB, AccessLevel.WRITER)

    async with world.uow() as uow:
        grants = await uow.get(AccessGrantRepository).find_all_for_entity(_todo("1"))

    assert again.ref_id == first.ref_id
    assert [(grant.ref_id, grant.access_level) for grant in grants] == [
        (first.ref_id, AccessLevel.WRITER)
    ]


async def requests_are_found_by_entity_by_user_and_by_owner(world: World) -> None:
    """Archived ones only when asked for."""
    await store_grant(world, _todo("1"), _ANN, AccessLevel.OWNER)
    bob_on_1 = await store_request(world, _todo("1"), _BOB)
    cat_on_1 = await store_request(
        world, _todo("1"), _CAT, archival_reason=JupiterArchivalReason.USER
    )
    bob_on_2 = await store_request(world, _habit("2"), _BOB)

    async with world.uow() as uow:
        repository = uow.get(AccessRequestRepository)
        on_1 = await repository.find_all_for_entity(_todo("1"))
        on_1_archived = await repository.find_all_for_entity(
            _todo("1"), allow_archived=True
        )
        on_many = await repository.find_all_for_entities([_todo("1"), _habit("2")])
        on_many_archived = await repository.find_all_for_entities(
            [_todo("1")], allow_archived=True
        )
        on_none = await repository.find_all_for_entities([])
        of_bob = await repository.find_all_for_user(_BOB)
        of_cat = await repository.find_all_for_user(_CAT)
        of_cat_archived = await repository.find_all_for_user(_CAT, allow_archived=True)
        on_anns = await repository.find_all_for_entities_owned_by(_ANN)
        on_anns_archived = await repository.find_all_for_entities_owned_by(
            _ANN, allow_archived=True
        )
        on_bobs = await repository.find_all_for_entities_owned_by(_BOB)

    assert _ref_ids(on_1) == {bob_on_1.ref_id}
    assert _ref_ids(on_1_archived) == {bob_on_1.ref_id, cat_on_1.ref_id}
    assert _ref_ids(on_many) == {bob_on_1.ref_id, bob_on_2.ref_id}
    assert _ref_ids(on_many_archived) == {bob_on_1.ref_id, cat_on_1.ref_id}
    assert on_none == []
    assert _ref_ids(of_bob) == {bob_on_1.ref_id, bob_on_2.ref_id}
    assert of_cat == []
    assert _ref_ids(of_cat_archived) == {cat_on_1.ref_id}
    assert _ref_ids(on_anns) == {bob_on_1.ref_id}
    assert _ref_ids(on_anns_archived) == {bob_on_1.ref_id, cat_on_1.ref_id}
    assert on_bobs == []


async def a_request_is_upserted_by_entity_and_user(world: World) -> None:
    """Asking again re-opens the request there is, at the new level."""
    first = await store_request(world, _todo("1"), _BOB, AccessLevel.READER)
    ctx = world.domain_context()
    async with world.uow() as uow:
        repository = uow.get(AccessRequestRepository)
        await repository.save(first.mark_rejected(ctx))
    again = await store_request(world, _todo("1"), _BOB, AccessLevel.COMMENTER)

    async with world.uow() as uow:
        (request,) = await uow.get(AccessRequestRepository).find_all_for_entity(
            _todo("1")
        )

    assert again.ref_id == first.ref_id
    assert request.access_level == AccessLevel.COMMENTER
    assert request.status == AccessRequestStatus.REQUESTED


async def invites_are_found_by_grant(world: World) -> None:
    """Archived ones only when asked for."""
    grant_1 = (await store_grant(world, _todo("1"), _BOB)).ref_id
    grant_2 = (await store_grant(world, _todo("2"), _BOB)).ref_id
    first = await store_invite(world, grant_1)
    second = await store_invite(
        world, grant_2, archival_reason=JupiterArchivalReason.USER
    )

    async with world.uow() as uow:
        repository = uow.get(AccessInviteRepository)
        for_1 = await repository.find_all_for_grant(grant_1)
        for_2 = await repository.find_all_for_grant(grant_2)
        for_2_archived = await repository.find_all_for_grant(
            grant_2, allow_archived=True
        )
        for_both = await repository.find_all_for_grants([grant_1, grant_2])
        for_both_archived = await repository.find_all_for_grants(
            [grant_1, grant_2], allow_archived=True
        )
        for_none = await repository.find_all_for_grants([])

    assert _ref_ids(for_1) == {first.ref_id}
    assert for_2 == []
    assert _ref_ids(for_2_archived) == {second.ref_id}
    assert _ref_ids(for_both) == {first.ref_id}
    assert _ref_ids(for_both_archived) == {first.ref_id, second.ref_id}
    assert for_none == []


async def an_invite_is_upserted_by_grant(world: World) -> None:
    """Inviting again brings back the archived invite there is."""
    grant = await store_grant(world, _todo("1"), _BOB)
    first = await store_invite(
        world, grant.ref_id, archival_reason=JupiterArchivalReason.USER
    )
    again = await store_invite(world, grant.ref_id)

    async with world.uow() as uow:
        invites = await uow.get(AccessInviteRepository).find_all_for_grant(grant.ref_id)

    assert again.ref_id == first.ref_id
    assert _ref_ids(invites) == {first.ref_id}


async def a_status_is_created_saved_loaded_and_removed(world: World) -> None:
    """By its key, once."""
    domain_ref_id = await access_domain_ref_id(world)
    grant = await store_grant(world, _todo("1"), _BOB)
    status = AccessStatus.new_access_status(
        world.domain_context(),
        domain_ref_id,
        _todo("1"),
        _BOB,
        AccessLevel.READER,
        AccessStatusReason.GRANT,
        grant.ref_id,
    )
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        await repository.create(status)
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        with pytest.raises(RecordAlreadyExistsError):
            await repository.create(status)
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        await repository.save(
            status.update(
                world.domain_context(),
                access_level=UpdateAction.change_to(AccessLevel.WRITER),
                reason=UpdateAction.do_nothing(),
                access_grant_ref_id=UpdateAction.do_nothing(),
            )
        )
        loaded = await repository.load_by_key_optional(status.raw_key)
        assert loaded is not None
        assert loaded.access_level == AccessLevel.WRITER
        await repository.remove(status.raw_key)
        assert await repository.load_by_key_optional(status.raw_key) is None
        with pytest.raises(RecordNotFoundError):
            await repository.save(status)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(status.raw_key)


async def statuses_are_found_every_which_way(world: World) -> None:
    """By domain, user and type, entity, grant, or entity and user."""
    domain_ref_id = await access_domain_ref_id(world)
    grant_5 = (await store_grant(world, _todo("1"), _BOB)).ref_id
    grant_6 = (await store_grant(world, _todo("1"), _CAT)).ref_id
    bob_on_1 = await store_status(world, _todo("1"), _BOB, grant_5)
    cat_on_1 = await store_status(world, _todo("1"), _CAT, grant_6)
    bob_on_2 = await store_status(
        world, _habit("2"), _BOB, grant_5, reason=AccessStatusReason.INHERITED
    )

    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        in_domain = await repository.find_all(domain_ref_id)
        in_domains = await repository.find_all([domain_ref_id, EntityId("99")])
        bobs_todos = await repository.find_all_for_user(
            NamedEntityTag.TODO_TASK.value, _BOB
        )
        on_1 = await repository.find_all_for_entity(_todo("1"))
        on_many = await repository.find_all_for_entities([_todo("1"), _habit("2")])
        on_none = await repository.find_all_for_entities([])
        for_5 = await repository.find_all_for_grant(grant_5)
        for_many = await repository.find_all_for_grants([grant_5, grant_6])
        for_none = await repository.find_all_for_grants([])
        bob_on_1_loaded = await repository.load_optional_for_entity_and_user(
            _todo("1"), _BOB
        )
        nobody = await repository.load_optional_for_entity_and_user(_habit("2"), _CAT)
        bobs = await repository.load_all_for_entities_and_user(
            [_todo("1"), _habit("2"), _todo("9")], _BOB
        )
        bobs_none = await repository.load_all_for_entities_and_user([], _BOB)

    def keys(statuses: list[AccessStatus]) -> set[tuple[EntityLink, EntityId]]:
        # The world's user owns what signing up made, and has statuses for it.
        return {
            (status.entity, status.user_ref_id)
            for status in statuses
            if status.user_ref_id in (_BOB, _CAT)
        }

    every = {(_todo("1"), _BOB), (_todo("1"), _CAT), (_habit("2"), _BOB)}
    assert keys(in_domain) == every
    assert keys(in_domains) == every
    assert keys(bobs_todos) == {(_todo("1"), _BOB)}
    assert keys(on_1) == {(_todo("1"), _BOB), (_todo("1"), _CAT)}
    assert keys(on_many) == every
    assert on_none == []
    assert keys(for_5) == {(_todo("1"), _BOB), (_habit("2"), _BOB)}
    assert keys(for_many) == every
    assert for_none == []
    assert bob_on_1_loaded == bob_on_1
    assert nobody is None
    assert keys(bobs) == {(_todo("1"), _BOB), (_habit("2"), _BOB)}
    assert bobs_none == []
    assert cat_on_1.access_grant_ref_id == grant_6
    assert bob_on_2.reason == AccessStatusReason.INHERITED


async def a_status_is_upserted_by_entity_and_user(world: World) -> None:
    """Its level, reason and grant follow the last one."""
    first_grant = await store_grant(world, _todo("1"), _BOB)
    second_grant = await store_grant(world, _habit("2"), _BOB)
    await store_status(world, _todo("1"), _BOB, first_grant.ref_id)
    await store_status(
        world,
        _todo("1"),
        _BOB,
        second_grant.ref_id,
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )

    async with world.uow() as uow:
        (status,) = await uow.get(AccessStatusRepository).find_all_for_entity(
            _todo("1")
        )

    assert (status.access_level, status.reason, status.access_grant_ref_id) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
        second_grant.ref_id,
    )
