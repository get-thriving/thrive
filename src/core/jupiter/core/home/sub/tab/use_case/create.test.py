"""Tests for making a home tab."""

from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.testing.builders import a_tab, home_config_of, stored_tab
from jupiter.core.testing.world import World


async def test_a_tab_goes_last_among_those_of_its_screen(world: World) -> None:
    """With an empty placement."""
    first = await a_tab(world, "Today")
    second = await a_tab(world, "Plans")
    small = await a_tab(world, "Phone", target=HomeTabTarget.SMALL_SCREEN)

    config = await home_config_of(world)
    stored = await stored_tab(world, second)

    assert config.order_of_tabs == {
        HomeTabTarget.BIG_SCREEN: [first.ref_id, second.ref_id],
        HomeTabTarget.SMALL_SCREEN: [small.ref_id],
    }
    assert str(stored.name) == "Plans"
    assert stored.widget_placement.sections == []
