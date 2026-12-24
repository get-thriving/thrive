"""Tests for loading a published smart list item, as anyone."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.use_case.load_public import (
    SmartListItemLoadPublicArgs,
    SmartListItemLoadPublicUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_item_is_loaded_by_anyone(world: World) -> None:
    """With what hangs off it, but not its publishing."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_item_link(item))
    published = await publish_entity(world, smart_list_item_link(item), activate=True)

    result = await world.execute(
        SmartListItemLoadPublicUseCase,
        SmartListItemLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.item.ref_id == item.ref_id
    assert result.note is not None
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.publish_entity is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    draft = await publish_entity(world, smart_list_item_link(item))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            SmartListItemLoadPublicUseCase,
            SmartListItemLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_a_published_list_is_not_an_item(world: World) -> None:
    """Its items are loaded through it instead."""
    smart_list = await a_smart_list(world)
    published = await publish_entity(world, smart_list_link(smart_list), activate=True)

    with pytest.raises(
        InputValidationError, match="does not refer to a smart list item"
    ):
        await world.execute(
            SmartListItemLoadPublicUseCase,
            SmartListItemLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_an_item_of_an_archived_list_is_not_loaded(world: World) -> None:
    """Archiving the list takes its items away from the public."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    published = await publish_entity(world, smart_list_item_link(item), activate=True)
    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=smart_list.ref_id)
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            SmartListItemLoadPublicUseCase,
            SmartListItemLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        smart_list = await a_smart_list(world, as_user=u)
        item = await a_smart_list_item(world, smart_list.ref_id, as_user=u)
        return smart_list_item_link(item)

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            SmartListItemLoadPublicUseCase,
            SmartListItemLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
