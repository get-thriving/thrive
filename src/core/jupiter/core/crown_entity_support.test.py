"""Tests for the bases of the use cases on crown entities, and their access checks.

Each base is tried through the smart list use case built on it. Ann owns three
lists; Bob reads the first and writes the third; Cat has no access at all.
"""

from dataclasses import dataclass

import pytest
from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.apps.smart_lists.use_case.archive import SmartListArchiveUseCase
from jupiter.core.apps.smart_lists.use_case.create import SmartListCreateUseCase
from jupiter.core.apps.smart_lists.use_case.find import SmartListFindUseCase
from jupiter.core.apps.smart_lists.use_case.load import SmartListLoadUseCase
from jupiter.core.apps.smart_lists.use_case.remove import SmartListRemoveUseCase
from jupiter.core.apps.smart_lists.use_case.update import SmartListUpdateUseCase
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.testing.world import World
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


@dataclass(frozen=True)
class _Shares:
    bob: EntityId
    cat: EntityId
    read: SmartList
    hidden: SmartList
    written: SmartList

    @property
    def all_ids(self) -> list[EntityId]:
        return [self.read.ref_id, self.hidden.ref_id, self.written.ref_id]


async def _shares(world: World) -> _Shares:
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    read = await a_smart_list(world, "Read")
    hidden = await a_smart_list(world, "Hidden")
    written = await a_smart_list(world, "Written")
    await invite(world, link_to(read), bob)
    await invite(world, link_to(written), bob, level=AccessLevel.WRITER)
    return _Shares(bob, cat, read, hidden, written)


def _ids(lists: list[SmartList]) -> list[EntityId]:
    return [smart_list.ref_id for smart_list in lists]


async def _archive(world: World, smart_list: SmartList) -> None:
    async with world.uow() as uow:
        await uow.get_for(SmartList).save(
            smart_list.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )


async def test_loading_takes_reader_access(world: World) -> None:
    """To load or check one entity, and to read through the use case's reader."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListLoadUseCase)

    async with world.uow() as uow:
        loaded = await use_case.load_entity(
            uow, shares.bob, SmartList, shares.read.ref_id
        )
        await use_case.check_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        reader = use_case.crown_entity_reader(uow, shares.bob)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_entity(uow, shares.bob, SmartList, shares.hidden.ref_id)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_entity(uow, shares.cat, SmartList, shares.read.ref_id)

    assert loaded.ref_id == shares.read.ref_id
    assert isinstance(reader, AclCrownEntityReader)


async def test_finding_takes_reader_access(world: World) -> None:
    """And finds only what the user may read."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListFindUseCase)
    readable = [shares.read.ref_id, shares.written.ref_id]

    async with world.uow() as uow:
        loaded = await use_case.load_entity(
            uow, shares.bob, SmartList, shares.written.ref_id
        )
        await use_case.check_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        await use_case.check_entities(uow, shares.bob, SmartList, readable)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_entities(uow, shares.bob, SmartList, shares.all_ids)
        accessible = await use_case.find_accessible_ref_ids(uow, shares.bob, SmartList)
        found = await use_case.find_all_entities(uow, shares.bob, SmartList)
        filtered = await use_case.find_all_entities(
            uow,
            shares.bob,
            SmartList,
            filter_ref_ids=[shares.hidden.ref_id, shares.written.ref_id],
        )
        nothing = await use_case.find_all_entities(uow, shares.cat, SmartList)

    assert loaded.ref_id == shares.written.ref_id
    assert sorted(accessible, key=EntityId.as_int) == readable
    assert sorted(_ids(found), key=EntityId.as_int) == readable
    assert _ids(filtered) == [shares.written.ref_id]
    assert nothing == []


async def test_creating_takes_writer_access_and_sharing_ownership(
    world: World,
) -> None:
    """Reader access is enough only when asked for."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListCreateUseCase)

    async with world.uow() as uow:
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        read = await use_case.load_entity(
            uow,
            shares.bob,
            SmartList,
            shares.read.ref_id,
            minimum_access_level=AccessLevel.READER,
        )
        workspace_ref_id = await use_case.find_entity_workspace(uow, read)
        await use_case.check_entity(uow, shares.bob, SmartList, shares.written.ref_id)
        await use_case.check_entities(
            uow, shares.bob, SmartList, [shares.written.ref_id]
        )
        await use_case.check_can_share(
            uow, world.user_ref_id, SmartList, shares.written.ref_id
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_can_share(
                uow, shares.bob, SmartList, shares.written.ref_id
            )
        writable = await use_case.find_writable_ref_ids(uow, shares.bob, SmartList)
        accessible = await use_case.find_accessible_ref_ids(uow, shares.bob, SmartList)
        found = await use_case.find_all_entities(
            uow, shares.bob, SmartList, [shares.written.ref_id]
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.find_all_entities(
                uow, shares.bob, SmartList, [shares.read.ref_id]
            )

    assert workspace_ref_id == world.workspace_ref_id
    assert writable == [shares.written.ref_id]
    assert sorted(accessible, key=EntityId.as_int) == [
        shares.read.ref_id,
        shares.written.ref_id,
    ]
    assert _ids(found) == [shares.written.ref_id]


@pytest.mark.parametrize(
    "use_case_type", [SmartListCreateUseCase, SmartListUpdateUseCase]
)
async def test_a_created_entity_is_granted(
    world: World, use_case_type: type[SmartListCreateUseCase | SmartListUpdateUseCase]
) -> None:
    """At the level asked for, made together or after."""
    bob = await another_user(world)
    use_case = world.use_case(use_case_type)

    async with world.uow() as uow:
        collection = await uow.get_for(SmartListCollection).load_by_parent(
            world.workspace_ref_id
        )
        created = await use_case.create_entity(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            world.user_ref_id,
            SmartList.new_smart_list(
                world.domain_context(), collection.ref_id, SmartListName("Made"), None
            ),
        )
        if isinstance(use_case, SmartListCreateUseCase):
            await use_case.grant_access_after_create(
                world.domain_context(), uow, bob, created, AccessLevel.WRITER
            )

    anns = await status_of(world, link_to(created), world.user_ref_id)
    bobs = await status_of(world, link_to(created), bob)
    assert anns is not None
    assert anns.access_level == AccessLevel.OWNER
    if use_case_type is SmartListCreateUseCase:
        assert bobs is not None
        assert bobs.access_level == AccessLevel.WRITER


async def test_updating_takes_writer_access(world: World) -> None:
    """Or what is asked for."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListUpdateUseCase)

    async with world.uow() as uow:
        loaded = await use_case.load_entity(
            uow, shares.bob, SmartList, shares.written.ref_id
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        await use_case.check_entity(uow, shares.bob, SmartList, shares.written.ref_id)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_entities(
                uow, shares.bob, SmartList, [shares.read.ref_id]
            )
        found = await use_case.find_all_entities(
            uow,
            shares.bob,
            SmartList,
            [shares.read.ref_id],
            minimum_access_level=AccessLevel.READER,
        )
        generic = await use_case.find_all_generic(
            uow, shares.bob, SmartList, ref_id=[shares.written.ref_id]
        )
        none = await use_case.find_all_generic(
            uow, shares.bob, SmartList, ref_id=[EntityId("404")]
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.find_all_generic(
                uow, shares.bob, SmartList, ref_id=shares.all_ids
            )

    assert loaded.ref_id == shares.written.ref_id
    assert _ids(found) == [shares.read.ref_id]
    assert _ids(generic) == [shares.written.ref_id]
    assert none == []


async def test_an_update_links_only_to_what_is_in_the_same_workspace(
    world: World,
) -> None:
    """The workspace an entity is in is its owner's, whoever asks."""
    shares = await _shares(world)
    bobs = await a_smart_list(world, "Bob's", as_user=shares.bob)
    use_case = world.use_case(SmartListUpdateUseCase)

    async with world.uow() as uow:
        workspace_ref_id = await use_case.find_entity_workspace(uow, shares.written)
        await use_case.check_in_same_workspace(uow, shares.written, shares.read)
        with pytest.raises(InputValidationError, match="not in the workspace"):
            await use_case.check_in_same_workspace(uow, shares.written, bobs)

    assert workspace_ref_id == world.workspace_ref_id


async def test_the_workspace_of_an_entity_is_loaded_as_its_owners(
    world: World,
) -> None:
    """The asker's own when it is theirs, its owner's when it is shared."""
    shares = await _shares(world)
    bobs = await a_smart_list(world, "Bob's", as_user=shares.bob)
    use_case = world.use_case(SmartListUpdateUseCase)

    async with world.uow() as uow:
        bobs_workspace = await uow.get_for(Workspace).load_by_id(
            await use_case.find_entity_workspace(uow, bobs)
        )
        own = await use_case.load_entity_workspace(uow, bobs_workspace, bobs)
        shared = await use_case.load_entity_workspace(
            uow, bobs_workspace, shares.written
        )

    assert own is bobs_workspace
    assert shared.ref_id == world.workspace_ref_id


async def test_archiving_takes_writer_access(world: World) -> None:
    """Of what is not archived yet, unless asked."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListArchiveUseCase)
    await _archive(world, shares.written)

    async with world.uow() as uow:
        loaded = await use_case.load_entity(
            uow, shares.bob, SmartList, shares.written.ref_id, allow_archived=True
        )
        await use_case.check_entity(
            uow, shares.bob, SmartList, shares.written.ref_id, allow_archived=True
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        generic = await use_case.find_all_generic(
            uow,
            shares.bob,
            SmartList,
            allow_archived=True,
            ref_id=[shares.written.ref_id],
        )
        none = await use_case.find_all_generic(
            uow, shares.bob, SmartList, ref_id=[shares.written.ref_id]
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.find_all_generic(
                uow, shares.bob, SmartList, ref_id=[shares.read.ref_id]
            )

    assert loaded.archived
    assert _ids(generic) == [shares.written.ref_id]
    assert none == []


async def test_removing_takes_writer_access_archived_or_not(world: World) -> None:
    """What is removed is often archived first."""
    shares = await _shares(world)
    use_case = world.use_case(SmartListRemoveUseCase)
    await _archive(world, shares.written)

    async with world.uow() as uow:
        loaded = await use_case.load_entity(
            uow, shares.bob, SmartList, shares.written.ref_id
        )
        await use_case.check_entity(uow, shares.bob, SmartList, shares.written.ref_id)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_entity(uow, shares.bob, SmartList, shares.read.ref_id)
        generic = await use_case.find_all_generic(
            uow, shares.bob, SmartList, ref_id=[shares.written.ref_id]
        )
        none = await use_case.find_all_generic(
            uow, shares.bob, SmartList, ref_id=[EntityId("404")]
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.find_all_generic(
                uow, shares.bob, SmartList, ref_id=[shares.read.ref_id]
            )

    assert loaded.archived
    assert _ids(generic) == [shares.written.ref_id]
    assert none == []
