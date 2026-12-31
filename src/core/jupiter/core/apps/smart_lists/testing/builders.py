"""Builders for smart lists and their items, in a `World`."""

from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.sub.item.use_case.create import (
    SmartListItemCreateArgs,
    SmartListItemCreateUseCase,
)
from jupiter.core.apps.smart_lists.use_case.create import (
    SmartListCreateArgs,
    SmartListCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def a_smart_list(
    world: World, name: str = "Books", *, as_user: EntityId | None = None
) -> SmartList:
    """A new smart list of a user, with no icon."""
    result = await world.execute(
        SmartListCreateUseCase,
        SmartListCreateArgs(name=SmartListName(name), icon=None),
        as_user=as_user,
    )
    return result.new_smart_list


async def a_smart_list_item(
    world: World,
    smart_list_ref_id: EntityId,
    name: str = "Dune",
    *,
    as_user: EntityId | None = None,
) -> SmartListItem:
    """A new item of a smart list, not done and with no URL."""
    result = await world.execute(
        SmartListItemCreateUseCase,
        SmartListItemCreateArgs(
            smart_list_ref_id=smart_list_ref_id,
            name=SmartListItemName(name),
            is_done=False,
            url=None,
        ),
        as_user=as_user,
    )
    return result.new_smart_list_item


def smart_list_link(smart_list: SmartList) -> EntityLink:
    """The link to a smart list, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.SMART_LIST.value, smart_list.ref_id)


def smart_list_item_link(item: SmartListItem) -> EntityLink:
    """The link to a smart list item, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.SMART_LIST_ITEM.value, item.ref_id)


async def a_dressed_up_smart_list(world: World) -> tuple[SmartList, SmartListItem]:
    """A published smart list with a published item, and all that can hang off both."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(
        world, smart_list_link(smart_list), contact=False, location=False, publish=True
    )
    await dress_up(world, smart_list_item_link(item), publish=True)
    return smart_list, item
