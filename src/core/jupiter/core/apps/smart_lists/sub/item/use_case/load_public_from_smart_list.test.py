"""Tests for loading an item of a published smart list, as anyone."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.sub.item.use_case.load_public_from_smart_list import (
    SmartListItemLoadPublicFromSmartListArgs,
    SmartListItemLoadPublicFromSmartListUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(world: World, published: PublishEntity, ref_id: EntityId) -> None:
    await world.execute(
        SmartListItemLoadPublicFromSmartListUseCase,
        SmartListItemLoadPublicFromSmartListArgs(
            external_id=published.external_id, ref_id=ref_id
        ),
        as_user=AS_GUEST,
    )


async def test_an_item_of_a_published_list_is_loaded_by_anyone(
    world: World,
) -> None:
    """Without being published itself."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    published = await publish_entity(world, smart_list_link(smart_list), activate=True)

    result = await world.execute(
        SmartListItemLoadPublicFromSmartListUseCase,
        SmartListItemLoadPublicFromSmartListArgs(
            external_id=published.external_id, ref_id=item.ref_id
        ),
        as_user=AS_GUEST,
    )

    assert result.item.ref_id == item.ref_id
    assert result.publish_entity is None


async def test_an_item_of_another_list_is_not_loaded(world: World) -> None:
    """Publishing one list does not publish the items of another."""
    books = await a_smart_list(world, "Books")
    films = await a_smart_list(world, "Films")
    alien = await a_smart_list_item(world, films.ref_id, "Alien")
    published = await publish_entity(world, smart_list_link(books), activate=True)

    with pytest.raises(InputValidationError, match="does not belong"):
        await _load(world, published, alien.ref_id)


async def test_a_draft_list_shows_no_items(world: World) -> None:
    """Only a live one."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    draft = await publish_entity(world, smart_list_link(smart_list))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft, item.ref_id)


async def test_a_published_item_is_not_a_list(world: World) -> None:
    """Its own publishing goes through the item's load."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    published = await publish_entity(world, smart_list_item_link(item), activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a smart list"):
        await _load(world, published, item.ref_id)


async def test_an_archived_item_is_not_loaded(world: World) -> None:
    """Even from a live list."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    published = await publish_entity(world, smart_list_link(smart_list), activate=True)
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=item.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, published, item.ref_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return smart_list_link(await a_smart_list(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published, EntityId("1"))
