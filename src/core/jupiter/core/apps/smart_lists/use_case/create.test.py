"""Tests for creating a smart list."""

import pytest
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list, smart_list_link
from jupiter.core.apps.smart_lists.use_case.create import (
    SmartListCreateArgs,
    SmartListCreateUseCase,
)
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import status_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_smart_list_is_made_for_its_maker(world: World) -> None:
    """In the workspace's collection, owned by its maker."""
    result = await world.execute(
        SmartListCreateUseCase,
        SmartListCreateArgs(name=SmartListName("Books"), icon=EntityIcon("📚")),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(SmartList).load_by_id(result.new_smart_list.ref_id)
    status = await status_of(world, smart_list_link(stored), world.user_ref_id)
    assert stored == result.new_smart_list
    assert str(stored.name) == "Books"
    assert stored.icon == EntityIcon("📚")
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_smart_lists_need_the_feature(world: World) -> None:
    """Without it there are none to make."""
    await world.set_workspace_feature(WorkspaceFeature.SMART_LISTS, False)

    with pytest.raises(UnavailableForContextError):
        await a_smart_list(world)
