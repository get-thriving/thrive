"""Tests for the home widget entity."""

import pytest
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.widget.properties.empty import EmptyHomeWidgetProperties
from jupiter.core.home.sub.widget.properties.key_habits_streaks import (
    KeyHabitsStreaksHomeWidgetProperties,
)
from jupiter.core.home.sub.widget.root import HomeWidget
from jupiter.core.home.widget import WidgetDimension, WidgetGeometry, WidgetType
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _widget(
    the_type: WidgetType = WidgetType.KEY_HABITS_STREAKS,
    target: HomeTabTarget = HomeTabTarget.BIG_SCREEN,
    dimension: WidgetDimension = WidgetDimension.DIM_1x1,
    properties: (
        KeyHabitsStreaksHomeWidgetProperties | EmptyHomeWidgetProperties | None
    ) = None,
) -> HomeWidget:
    return HomeWidget.new_home_widget(
        make_domain_context(),
        home_tab_ref_id=EntityId("7"),
        home_tab_target=target,
        the_type=the_type,
        geometry=WidgetGeometry(row=0, col=0, dimension=dimension),
        properties=properties,
    )


def test_a_new_widget_starts_with_the_properties_of_its_type() -> None:
    """And is named for its tab."""
    widget = _widget()

    assert widget.properties == KeyHabitsStreaksHomeWidgetProperties.new([])
    assert str(widget.name) == "Widget on big-screen 7"


def test_a_widget_takes_only_a_size_its_type_allows() -> None:
    """On the screen of its tab."""
    with pytest.raises(InputValidationError, match="not allowed"):
        _widget(WidgetType.MOTD, dimension=WidgetDimension.DIM_3x3)
    with pytest.raises(InputValidationError, match="not allowed"):
        _widget(
            WidgetType.MOTD,
            target=HomeTabTarget.SMALL_SCREEN,
            dimension=WidgetDimension.DIM_2x1,
        )


def test_a_widget_takes_only_properties_of_its_type() -> None:
    """When made and when changed."""
    with pytest.raises(InputValidationError, match="does not take"):
        _widget(properties=EmptyHomeWidgetProperties.new())
    with pytest.raises(InputValidationError, match="does not take"):
        _widget().update_properties(
            make_domain_context(), EmptyHomeWidgetProperties.new()
        )

    habits = KeyHabitsStreaksHomeWidgetProperties.new([EntityId("3")])
    assert _widget().update_properties(make_domain_context(), habits).properties == (
        habits
    )


def test_a_widget_moves_and_resizes_within_what_its_type_allows() -> None:
    """Another size is refused."""
    widget = _widget()

    moved = widget.move_and_resize(
        make_domain_context(), HomeTabTarget.BIG_SCREEN, 2, 1, WidgetDimension.DIM_2x1
    )

    assert moved.geometry == WidgetGeometry(
        row=2, col=1, dimension=WidgetDimension.DIM_2x1
    )
    with pytest.raises(InputValidationError, match="not allowed"):
        widget.move_and_resize(
            make_domain_context(),
            HomeTabTarget.BIG_SCREEN,
            0,
            0,
            WidgetDimension.DIM_3x3,
        )
