"""Tests for the home tab entity."""

from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.home.sub.tab.root import HomeTab
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.tab.widget_placement import (
    BigScreenHomeTabWidgetPlacement,
    SmallScreenHomeTabWidgetPlacement,
)
from jupiter.core.home.widget import WidgetDimension, WidgetGeometry
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction

W = EntityId("5")


def _tab(target: HomeTabTarget = HomeTabTarget.BIG_SCREEN) -> HomeTab:
    return HomeTab.new_home_tab(
        make_domain_context(),
        home_config_ref_id=EntityId("1"),
        target=target,
        name=EntityName("Today"),
        icon=None,
    )


def test_a_new_tab_has_an_empty_placement_for_its_screen() -> None:
    """Big or small."""
    assert isinstance(_tab().widget_placement, BigScreenHomeTabWidgetPlacement)
    assert isinstance(
        _tab(HomeTabTarget.SMALL_SCREEN).widget_placement,
        SmallScreenHomeTabWidgetPlacement,
    )


def test_an_update_changes_only_what_is_given() -> None:
    """The name stays when only the icon changes."""
    updated = _tab().update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        icon=UpdateAction.change_to(EntityIcon("🏠")),
    )

    assert updated.name == EntityName("Today")
    assert updated.icon == EntityIcon("🏠")


def test_a_widget_is_placed_moved_and_taken_off() -> None:
    """Through the placement of the tab."""
    ctx = make_domain_context()
    one = WidgetGeometry(row=0, col=0, dimension=WidgetDimension.DIM_1x1)
    two = WidgetGeometry(row=0, col=2, dimension=WidgetDimension.DIM_1x1)

    placed = _tab().add_widget(ctx, W, one)
    moved = placed.move_widget_to(ctx, W, two)
    gone = moved.remove_widget(ctx, W)

    assert [s.geometry for s in placed.widget_placement.sections] == [one]
    assert [s.geometry for s in moved.widget_placement.sections] == [two]
    assert gone.widget_placement.sections == []
