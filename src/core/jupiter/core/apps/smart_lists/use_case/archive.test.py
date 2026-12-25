"""Tests for archiving a smart list."""

import pytest
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.testing.builders import (
    a_dressed_up_smart_list,
    a_smart_list,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World


async def test_a_smart_list_is_archived_with_its_items_and_all_they_own(
    world: World,
) -> None:
    """Tags, contacts, places, notes and publishing, of the list and its items."""
    smart_list, item = await a_dressed_up_smart_list(world)

    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=smart_list.ref_id)
    )

    async with world.uow() as uow:
        stored = await uow.get_for(SmartList).load_by_id(
            smart_list.ref_id, allow_archived=True
        )
        stored_item = await uow.get_for(SmartListItem).load_by_id(
            item.ref_id, allow_archived=True
        )
    assert stored.archived
    assert stored.archival_reason == JupiterArchivalReason.USER.value
    assert stored_item.archived
    list_left = await what_hangs_off(world, smart_list_link(smart_list))
    item_left = await what_hangs_off(world, smart_list_item_link(item))
    assert list_left["publish_entities"] == [True]
    assert item_left["contact_links"] == [True]
    assert item_left["publish_entities"] == [True]
    for left in (list_left, item_left):
        assert all(all(archived) for archived in left.values()), left


async def test_a_reader_cannot_archive_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await invite(world, smart_list_link(smart_list), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            SmartListArchiveUseCase,
            SmartListArchiveArgs(ref_id=smart_list.ref_id),
            as_user=bob,
        )
