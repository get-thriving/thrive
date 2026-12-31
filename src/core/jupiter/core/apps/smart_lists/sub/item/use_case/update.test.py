"""Tests for updating a smart list item."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.sub.item.use_case.update import (
    SmartListItemUpdateArgs,
    SmartListItemUpdateUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.url import URL
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _mark_done(ref_id: EntityId) -> SmartListItemUpdateArgs:
    return SmartListItemUpdateArgs(
        ref_id=ref_id,
        name=UpdateAction.do_nothing(),
        is_done=UpdateAction.change_to(True),
        url=UpdateAction.do_nothing(),
    )


async def test_an_item_is_renamed_and_given_a_link(world: World) -> None:
    """And stays so."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)

    result = await world.execute(
        SmartListItemUpdateUseCase,
        SmartListItemUpdateArgs(
            ref_id=item.ref_id,
            name=UpdateAction.change_to(SmartListItemName("Dune Messiah")),
            is_done=UpdateAction.do_nothing(),
            url=UpdateAction.change_to(URL("https://example.com/messiah")),
        ),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(SmartListItem).load_by_id(item.ref_id)
    assert stored == result.updated_smart_list_item
    assert str(stored.name) == "Dune Messiah"
    assert stored.url == URL("https://example.com/messiah")
    assert not stored.is_done


async def test_a_writer_of_the_list_ticks_it_off_but_a_reader_cannot(
    world: World,
) -> None:
    """The list's sharing reaches its items."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await invite(world, smart_list_link(smart_list), bob, level=AccessLevel.READER)
    await invite(world, smart_list_link(smart_list), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            SmartListItemUpdateUseCase, _mark_done(item.ref_id), as_user=bob
        )
    result = await world.execute(
        SmartListItemUpdateUseCase, _mark_done(item.ref_id), as_user=grace
    )
    assert result.updated_smart_list_item.is_done
