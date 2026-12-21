"""Tests for reordering the tabs of the home page."""

import pytest
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.testing.builders import a_tab, home_config_of
from jupiter.core.home.use_case.reoder_tabs import ReorderTabsArgs, ReorderTabsUseCase
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _reorder(
    world: World,
    order: list[EntityId],
    target: HomeTabTarget = HomeTabTarget.BIG_SCREEN,
) -> None:
    await world.execute(
        ReorderTabsUseCase, ReorderTabsArgs(target=target, order_of_tabs=order)
    )


async def test_the_tabs_of_a_screen_are_reordered(world: World) -> None:
    """Those of the other screen stay."""
    first = await a_tab(world, "Today")
    second = await a_tab(world, "Plans")
    small = await a_tab(world, "Phone", target=HomeTabTarget.SMALL_SCREEN)

    await _reorder(world, [second.ref_id, first.ref_id])

    assert (await home_config_of(world)).order_of_tabs == {
        HomeTabTarget.BIG_SCREEN: [second.ref_id, first.ref_id],
        HomeTabTarget.SMALL_SCREEN: [small.ref_id],
    }


async def test_the_order_must_have_each_tab_once(world: World) -> None:
    """None left out, none from elsewhere, none twice."""
    first = await a_tab(world, "Today")
    second = await a_tab(world, "Plans")
    small = await a_tab(world, "Phone", target=HomeTabTarget.SMALL_SCREEN)

    for order in (
        [first.ref_id],
        [first.ref_id, second.ref_id, small.ref_id],
        [first.ref_id, second.ref_id, first.ref_id],
    ):
        with pytest.raises(InputValidationError):
            await _reorder(world, order)

    assert (await home_config_of(world)).order_of_tabs[HomeTabTarget.BIG_SCREEN] == [
        first.ref_id,
        second.ref_id,
    ]
