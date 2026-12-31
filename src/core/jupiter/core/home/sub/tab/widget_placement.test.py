"""Tests for how widgets are placed on a tab."""

import pytest
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.tab.widget_placement import (
    BigScreenHomeTabWidgetPlacement,
    HomeTabWidgetPlacementSection,
    SmallScreenHomeTabWidgetPlacement,
    build_home_tab_widget_placement,
)
from jupiter.core.home.widget import WidgetDimension, WidgetGeometry
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

A = EntityId("1")
B = EntityId("2")
C = EntityId("3")


def _at(row: int, col: int, dimension: WidgetDimension) -> WidgetGeometry:
    return WidgetGeometry(row=row, col=col, dimension=dimension)


def test_each_target_starts_with_an_empty_placement() -> None:
    """Of its kind, with room for a first widget."""
    big = build_home_tab_widget_placement(HomeTabTarget.BIG_SCREEN)
    small = build_home_tab_widget_placement(HomeTabTarget.SMALL_SCREEN)

    assert isinstance(big, BigScreenHomeTabWidgetPlacement)
    assert big.matrix == [[None] * 3, [None] * 3, [None] * 3]
    assert big.sections == []
    assert isinstance(small, SmallScreenHomeTabWidgetPlacement)
    assert small.matrix == [None] * 3


def test_a_big_screen_fills_the_cells_of_each_widget() -> None:
    """Column by column, with room left below."""
    placement = (
        BigScreenHomeTabWidgetPlacement.empty()
        .add_widget(A, _at(0, 0, WidgetDimension.DIM_1x2))
        .add_widget(B, _at(0, 2, WidgetDimension.DIM_2x1))
    )

    assert placement.matrix == [
        [A, None, None, None],
        [A, None, None, None],
        [B, B, None, None],
    ]
    assert placement.sections == [
        HomeTabWidgetPlacementSection(A, _at(0, 0, WidgetDimension.DIM_1x2)),
        HomeTabWidgetPlacementSection(B, _at(0, 2, WidgetDimension.DIM_2x1)),
    ]
    assert stored_and_read_back(placement) == placement


def test_widgets_cannot_overlap() -> None:
    """On either kind of screen."""
    big = BigScreenHomeTabWidgetPlacement.empty().add_widget(
        A, _at(0, 0, WidgetDimension.DIM_2x2)
    )
    small = SmallScreenHomeTabWidgetPlacement.empty().add_widget(
        A, _at(0, 0, WidgetDimension.DIM_2x1)
    )

    with pytest.raises(InputValidationError, match="overlaps"):
        big.add_widget(B, _at(1, 1, WidgetDimension.DIM_1x1))
    with pytest.raises(InputValidationError, match="overlaps"):
        small.add_widget(B, _at(1, 0, WidgetDimension.DIM_1x1))


@pytest.mark.parametrize(
    "geometry",
    [
        _at(0, 3, WidgetDimension.DIM_1x1),
        _at(0, -1, WidgetDimension.DIM_1x1),
        _at(0, 2, WidgetDimension.DIM_1x2),
        _at(0, 1, WidgetDimension.DIM_1x3),
        _at(-1, 0, WidgetDimension.DIM_1x1),
    ],
)
def test_a_big_screen_widget_must_fit_in_the_grid(geometry: WidgetGeometry) -> None:
    """Three columns wide, from the first row on."""
    with pytest.raises(InputValidationError):
        BigScreenHomeTabWidgetPlacement.empty().add_widget(A, geometry)


@pytest.mark.parametrize(
    "geometry",
    [
        _at(0, 1, WidgetDimension.DIM_1x1),
        _at(0, 0, WidgetDimension.DIM_1x2),
        _at(-1, 0, WidgetDimension.DIM_1x1),
    ],
)
def test_a_small_screen_widget_must_fit_in_its_column(
    geometry: WidgetGeometry,
) -> None:
    """One column wide, from the first row on."""
    with pytest.raises(InputValidationError):
        SmallScreenHomeTabWidgetPlacement.empty().add_widget(A, geometry)


def test_a_k_sized_widget_is_last_in_its_column() -> None:
    """Nothing can go below it."""
    big = BigScreenHomeTabWidgetPlacement.empty().add_widget(
        A, _at(0, 0, WidgetDimension.DIM_kx1)
    )
    small = SmallScreenHomeTabWidgetPlacement.empty().add_widget(
        A, _at(0, 0, WidgetDimension.DIM_kx1)
    )

    with pytest.raises(InputValidationError, match="must be last"):
        big.add_widget(B, _at(2, 0, WidgetDimension.DIM_1x1))
    with pytest.raises(InputValidationError, match="must be last"):
        small.add_widget(B, _at(2, 0, WidgetDimension.DIM_1x1))
    assert big.add_widget(B, _at(2, 1, WidgetDimension.DIM_1x1)).matrix[1][2] == B


def test_a_widget_moves_and_goes() -> None:
    """Its cells move with it, and are freed when it goes."""
    big = (
        BigScreenHomeTabWidgetPlacement.empty()
        .add_widget(A, _at(0, 0, WidgetDimension.DIM_1x1))
        .add_widget(B, _at(0, 1, WidgetDimension.DIM_1x1))
    )
    small = (
        SmallScreenHomeTabWidgetPlacement.empty()
        .add_widget(A, _at(0, 0, WidgetDimension.DIM_1x1))
        .add_widget(B, _at(1, 0, WidgetDimension.DIM_1x1))
    )

    moved_big = big.move_widget_to(A, _at(1, 2, WidgetDimension.DIM_1x1))
    moved_small = small.move_widget_to(A, _at(2, 0, WidgetDimension.DIM_2x1))

    assert moved_big.matrix[0][0] is None
    assert moved_big.matrix[2][1] == A
    assert moved_small.matrix[:4] == [None, B, A, A]
    assert moved_big.remove_widget(A).sections == [
        HomeTabWidgetPlacementSection(B, _at(0, 1, WidgetDimension.DIM_1x1))
    ]
    assert C not in moved_small.remove_widget(C).matrix
    assert moved_small.remove_widget(A).matrix == [None, B, None, None]


def test_a_small_screen_widget_cannot_move_to_a_wide_size() -> None:
    """One column only."""
    small = SmallScreenHomeTabWidgetPlacement.empty().add_widget(
        A, _at(0, 0, WidgetDimension.DIM_1x1)
    )

    with pytest.raises(InputValidationError, match="not allowed for small screen"):
        small.move_widget_to(A, _at(0, 0, WidgetDimension.DIM_1x2))
