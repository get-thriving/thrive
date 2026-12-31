"""Tests for the home config of a workspace."""

from jupiter.core.home.config import HomeConfig
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId

A = EntityId("1")
B = EntityId("2")
C = EntityId("3")


def test_a_new_config_has_no_tabs() -> None:
    """For either kind of screen."""
    config = HomeConfig.new_home_config(make_domain_context(), EntityId("9"))

    assert config.order_of_tabs == {
        HomeTabTarget.BIG_SCREEN: [],
        HomeTabTarget.SMALL_SCREEN: [],
    }


def test_tabs_are_added_reordered_and_removed() -> None:
    """Only for their own kind of screen."""
    ctx = make_domain_context()
    config = (
        HomeConfig.new_home_config(ctx, EntityId("9"))
        .add_tab(ctx, HomeTabTarget.BIG_SCREEN, A)
        .add_tab(ctx, HomeTabTarget.BIG_SCREEN, B)
        .add_tab(ctx, HomeTabTarget.SMALL_SCREEN, C)
    )

    reordered = config.reoder_tabs(ctx, HomeTabTarget.BIG_SCREEN, [B, A])
    removed = reordered.remove_tab(ctx, HomeTabTarget.BIG_SCREEN, B)

    assert config.order_of_tabs[HomeTabTarget.BIG_SCREEN] == [A, B]
    assert reordered.order_of_tabs[HomeTabTarget.BIG_SCREEN] == [B, A]
    assert removed.order_of_tabs == {
        HomeTabTarget.BIG_SCREEN: [A],
        HomeTabTarget.SMALL_SCREEN: [C],
    }
