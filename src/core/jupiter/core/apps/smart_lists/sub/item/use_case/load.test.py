"""Tests for loading a smart list item."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.sub.item.use_case.load import (
    SmartListItemLoadArgs,
    SmartListItemLoadUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_link,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_item_is_loaded(world: World) -> None:
    """As it is."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)

    result = await world.execute(
        SmartListItemLoadUseCase,
        SmartListItemLoadArgs(ref_id=item.ref_id, allow_archived=None),
    )

    assert result.item == item


async def test_an_archived_item_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=item.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            SmartListItemLoadUseCase,
            SmartListItemLoadArgs(ref_id=item.ref_id, allow_archived=False),
        )
    result = await world.execute(
        SmartListItemLoadUseCase,
        SmartListItemLoadArgs(ref_id=item.ref_id, allow_archived=True),
    )
    assert result.item.archived


async def test_another_user_loads_an_item_once_its_list_is_shared(
    world: World,
) -> None:
    """Not before."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    args = SmartListItemLoadArgs(ref_id=item.ref_id, allow_archived=None)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(SmartListItemLoadUseCase, args, as_user=bob)

    await invite(world, smart_list_link(smart_list), bob)
    result = await world.execute(SmartListItemLoadUseCase, args, as_user=bob)
    assert result.item.ref_id == item.ref_id
