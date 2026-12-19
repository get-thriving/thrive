"""Tests for the readers of crown entities, with access control or without."""

import pytest
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
)
from jupiter.core.crown_entity_reader import (
    AclCrownEntityReader,
    CrownEntityReader,
    UnrestrictedCrownEntityReader,
    _acl_allow_archived,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import EnumValue


async def _three_lists(world: World) -> tuple[EntityId, list[SmartList]]:
    """Bob, and Ann's three lists, of which Bob reads the first and the last."""
    bob = await another_user(world)
    lists = [await a_smart_list(world, name) for name in ("One", "Two", "Three")]
    await invite(world, link_to(lists[0]), bob)
    await invite(world, link_to(lists[2]), bob, level=AccessLevel.COMMENTER)
    return bob, lists


def _ids(lists: list[SmartList]) -> list[EntityId]:
    return [smart_list.ref_id for smart_list in lists]


@pytest.mark.parametrize(
    ("allow_archived", "for_acl"),
    [
        (False, False),
        (True, True),
        (JupiterArchivalReason.USER, True),
        ([JupiterArchivalReason.USER], True),
    ],
)
def test_an_archival_filter_lets_archived_ones_through_the_acl(
    allow_archived: bool | EnumValue | list[EnumValue],
    for_acl: bool,
) -> None:
    """Any reasons asked for are a yes to the access check."""
    assert _acl_allow_archived(allow_archived) is for_acl


async def test_both_readers_read_the_same_way(world: World) -> None:
    """As crown entity readers, for what the user owns."""
    smart_list = await a_smart_list(world)

    async with world.uow() as uow:
        readers: list[CrownEntityReader] = [
            AclCrownEntityReader(uow, world.user_ref_id),
            UnrestrictedCrownEntityReader(uow),
        ]
        loaded = [
            await reader.load_entity(SmartList, smart_list.ref_id) for reader in readers
        ]

    assert loaded == [smart_list, smart_list]


async def test_the_acl_reader_loads_what_the_user_may_read(world: World) -> None:
    """And refuses the rest."""
    bob, lists = await _three_lists(world)

    async with world.uow() as uow:
        reader = AclCrownEntityReader(uow, bob)
        loaded = await reader.load_entity(SmartList, lists[0].ref_id)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await reader.load_entity(SmartList, lists[1].ref_id)

    assert loaded.ref_id == lists[0].ref_id


async def test_the_acl_reader_keeps_what_the_user_may_read_in_order(
    world: World,
) -> None:
    """Whether it is checking, finding, loading or sifting."""
    bob, lists = await _three_lists(world)
    readable = [lists[0], lists[2]]

    async with world.uow() as uow:
        reader = AclCrownEntityReader(uow, bob)
        checked = await reader.check_all_entities(SmartList, _ids(lists)[::-1])
        found = await reader.find_all_entities(SmartList)
        loaded = await reader.load_all_entities(SmartList, _ids(lists))
        retained = await reader.retain_accessible_entities(SmartList, lists)
        assert await reader.check_all_entities(SmartList, []) == []
        assert await reader.load_all_entities(SmartList, [lists[1].ref_id]) == []
        assert await reader.retain_accessible_entities(SmartList, []) == []

    assert checked == _ids(readable)[::-1]
    assert _ids(found) == _ids(readable)
    assert sorted(_ids(loaded), key=EntityId.as_int) == _ids(readable)
    assert _ids(retained) == _ids(readable)


async def test_the_unrestricted_reader_reads_everything(world: World) -> None:
    """Whoever owns it."""
    _, lists = await _three_lists(world)

    async with world.uow() as uow:
        reader = UnrestrictedCrownEntityReader(uow)
        loaded = await reader.load_entity(SmartList, lists[1].ref_id)
        checked = await reader.check_all_entities(SmartList, _ids(lists))
        found = await reader.find_all_entities(SmartList)
        loaded_all = await reader.load_all_entities(SmartList, _ids(lists))
        retained = await reader.retain_accessible_entities(SmartList, lists)
        assert await reader.load_all_entities(SmartList, []) == []
        assert await reader.retain_accessible_entities(SmartList, []) == []

    assert loaded.ref_id == lists[1].ref_id
    assert checked == _ids(lists)
    assert set(_ids(lists)) <= set(_ids(found))
    assert sorted(_ids(loaded_all), key=EntityId.as_int) == _ids(lists)
    assert _ids(retained) == _ids(lists)
