"""Tests for removing a home tab."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.tab.use_case.remove import (
    HomeTabRemoveArgs,
    HomeTabRemoveUseCase,
)
from jupiter.core.home.testing.builders import (
    a_tab,
    a_widget,
    home_config_of,
    stored_tab,
    stored_widget,
)
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_tab_and_its_widgets_are_gone(world: World) -> None:
    """And it leaves the order of tabs."""
    tab = await a_tab(world, target=HomeTabTarget.SMALL_SCREEN)
    widget = await a_widget(world, tab)

    await world.execute(HomeTabRemoveUseCase, HomeTabRemoveArgs(ref_id=tab.ref_id))

    with pytest.raises(EntityNotFoundError):
        await stored_tab(world, tab)
    with pytest.raises(EntityNotFoundError):
        await stored_widget(world, widget)
    assert (await home_config_of(world)).order_of_tabs[HomeTabTarget.SMALL_SCREEN] == []


async def test_only_the_owner_removes_a_tab(world: World) -> None:
    """Another user is refused."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HomeTabRemoveUseCase, HomeTabRemoveArgs(ref_id=tab.ref_id), as_user=bob
        )

    assert await stored_tab(world, tab) is not None
