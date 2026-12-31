"""Tests for archiving a home tab."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.tab.use_case.archive import (
    HomeTabArchiveArgs,
    HomeTabArchiveUseCase,
)
from jupiter.core.home.testing.builders import (
    a_tab,
    a_widget,
    home_config_of,
    stored_tab,
    stored_widget,
)
from jupiter.core.testing.world import World


async def test_the_tab_and_its_widgets_are_archived(world: World) -> None:
    """And it leaves the order of tabs."""
    tab = await a_tab(world)
    other = await a_tab(world, "Plans")
    widget = await a_widget(world, tab)

    await world.execute(HomeTabArchiveUseCase, HomeTabArchiveArgs(ref_id=tab.ref_id))

    assert (await stored_tab(world, tab)).archived
    assert (await stored_widget(world, widget)).archived
    assert (await home_config_of(world)).order_of_tabs[HomeTabTarget.BIG_SCREEN] == [
        other.ref_id
    ]


async def test_only_the_owner_archives_a_tab(world: World) -> None:
    """Another user is refused, and the tab stays in its place."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HomeTabArchiveUseCase, HomeTabArchiveArgs(ref_id=tab.ref_id), as_user=bob
        )

    assert not (await stored_tab(world, tab)).archived
    assert (await home_config_of(world)).order_of_tabs[HomeTabTarget.BIG_SCREEN] == [
        tab.ref_id
    ]
