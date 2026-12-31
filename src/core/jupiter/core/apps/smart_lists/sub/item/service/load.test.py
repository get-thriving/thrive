"""Tests for loading a smart list item with what hangs off it."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.service.load import SmartListItemLoadService
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_bare_item_is_loaded(world: World) -> None:
    """With nothing hanging off it."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)

    async with world.uow() as uow:
        result = await SmartListItemLoadService().do_it(
            uow, world.workspace_ref_id, item.ref_id
        )

    assert result.item == item
    assert (result.generic_tags, result.contacts) == ([], [])
    assert result.location is None
    assert result.note is None
    assert result.publish_entity is None


async def test_an_item_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Tags, contacts, its place, its note and its publishing, when asked for."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_item_link(item))
    published = await publish_entity(world, smart_list_item_link(item))

    async with world.uow() as uow:
        result = await SmartListItemLoadService().do_it(
            uow, world.workspace_ref_id, item.ref_id
        )
        unpublished = await SmartListItemLoadService().do_it(
            uow, world.workspace_ref_id, item.ref_id, include_publish_entity=False
        )

    assert [str(tag.name) for tag in result.generic_tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert str(result.location.name) == "Big Ben"
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert unpublished.publish_entity is None


async def test_an_archived_item_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=item.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await SmartListItemLoadService().do_it(
                uow, world.workspace_ref_id, item.ref_id
            )
        result = await SmartListItemLoadService().do_it(
            uow, world.workspace_ref_id, item.ref_id, allow_archived=True
        )
    assert result.item.archived
