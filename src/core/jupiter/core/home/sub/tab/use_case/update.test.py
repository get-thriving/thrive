"""Tests for changing a home tab."""

import pytest
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.tab.root import HomeTab
from jupiter.core.home.sub.tab.use_case.update import (
    HomeTabUpdateArgs,
    HomeTabUpdateUseCase,
)
from jupiter.core.home.testing.builders import a_tab, stored_tab
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


async def _rename(
    world: World, tab: HomeTab, name: str, *, as_user: EntityId | None = None
) -> HomeTab:
    result = await world.execute(
        HomeTabUpdateUseCase,
        HomeTabUpdateArgs(
            ref_id=tab.ref_id,
            name=UpdateAction.change_to(EntityName(name)),
            icon=UpdateAction.change_to(EntityIcon("📅")),
        ),
        as_user=as_user,
    )
    return result.updated_home_tab


async def test_the_name_and_icon_change(world: World) -> None:
    """And are kept."""
    tab = await a_tab(world)

    updated = await _rename(world, tab, "This week")

    assert updated == await stored_tab(world, tab)
    assert str(updated.name) == "This week"
    assert updated.icon == EntityIcon("📅")


async def test_only_the_owner_changes_a_tab(world: World) -> None:
    """Another user is refused."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _rename(world, tab, "Mine", as_user=bob)
