"""Tests for removing a smart list item."""

import pytest
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.sub.item.use_case.remove import (
    SmartListItemRemoveArgs,
    SmartListItemRemoveUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_dressed_up_smart_list,
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_item_is_removed_with_all_it_owns(world: World) -> None:
    """Its list stays."""
    smart_list, item = await a_dressed_up_smart_list(world)

    await world.execute(
        SmartListItemRemoveUseCase, SmartListItemRemoveArgs(ref_id=item.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(SmartListItem).load_by_id(
                item.ref_id, allow_archived=True
            )
        await uow.get_for(SmartList).load_by_id(smart_list.ref_id)
    left = await what_hangs_off(world, smart_list_item_link(item))
    assert all(found == [] for found in left.values()), left


async def test_a_reader_cannot_remove_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await invite(world, smart_list_link(smart_list), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            SmartListItemRemoveUseCase,
            SmartListItemRemoveArgs(ref_id=item.ref_id),
            as_user=bob,
        )
