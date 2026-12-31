"""Tests for adding an item to a smart list."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.sub.item.use_case.create import (
    SmartListItemCreateArgs,
    SmartListItemCreateUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.common.url import URL
from jupiter.core.testing.world import World


async def test_an_item_is_added_to_a_list(world: World) -> None:
    """With its name, doneness and link, owned by the list's owner."""
    smart_list = await a_smart_list(world)

    result = await world.execute(
        SmartListItemCreateUseCase,
        SmartListItemCreateArgs(
            smart_list_ref_id=smart_list.ref_id,
            name=SmartListItemName("Dune"),
            is_done=True,
            url=URL("https://example.com/dune"),
        ),
    )

    item = result.new_smart_list_item
    async with world.uow() as uow:
        stored = await uow.get_for(SmartListItem).load_by_id(item.ref_id)
    status = await status_of(world, smart_list_item_link(item), world.user_ref_id)
    assert stored == item
    assert item.smart_list.ref_id == smart_list.ref_id
    assert item.is_done
    assert item.url == URL("https://example.com/dune")
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_writer_adds_items_that_the_lists_owner_owns(world: World) -> None:
    """A reader adds none."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    smart_list = await a_smart_list(world)
    await invite(world, smart_list_link(smart_list), bob, level=AccessLevel.READER)
    await invite(world, smart_list_link(smart_list), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_smart_list_item(world, smart_list.ref_id, as_user=bob)
    item = await a_smart_list_item(world, smart_list.ref_id, as_user=grace)

    owner = await status_of(world, smart_list_item_link(item), world.user_ref_id)
    writer = await status_of(world, smart_list_item_link(item), grace)
    assert owner is not None
    assert owner.access_level == AccessLevel.OWNER
    assert writer is not None
    assert writer.access_level == AccessLevel.WRITER
