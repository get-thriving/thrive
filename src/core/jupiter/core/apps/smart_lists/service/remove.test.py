"""Tests for removing a smart list."""

import pytest
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.service.remove import SmartListRemoveService
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.testing.builders import (
    a_dressed_up_smart_list,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_smart_list_is_removed_with_its_items_and_all_they_own(
    world: World,
) -> None:
    """Tags, contacts, places, notes and publishing, of the list and its items."""
    smart_list, item = await a_dressed_up_smart_list(world)

    async with world.uow() as uow:
        await SmartListRemoveService().execute(
            world.domain_context(), uow, NoOpProgressReporter(), smart_list
        )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(SmartList).load_by_id(
                smart_list.ref_id, allow_archived=True
            )
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(SmartListItem).load_by_id(
                item.ref_id, allow_archived=True
            )
    for owner in (smart_list_link(smart_list), smart_list_item_link(item)):
        left = await what_hangs_off(world, owner)
        assert all(found == [] for found in left.values()), (owner, left)
