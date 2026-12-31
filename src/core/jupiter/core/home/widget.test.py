"""Tests for the types, sizes and constraints of home widgets."""

import pytest
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.widget import (
    WIDGET_CONSTRAINTS,
    WidgetDimension,
    WidgetGeometry,
    WidgetType,
    WidgetTypeConstraints,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


@pytest.mark.parametrize(
    ("dimension", "rows", "cols", "k_sized"),
    [
        (WidgetDimension.DIM_1x1, 1, 1, False),
        (WidgetDimension.DIM_1x3, 1, 3, False),
        (WidgetDimension.DIM_2x1_SMALL_SCREEN_FLEX, 2, 1, False),
        (WidgetDimension.DIM_3x2, 3, 2, False),
        (WidgetDimension.DIM_kx1, 1, 1, True),
        (WidgetDimension.DIM_kx3, 1, 3, True),
    ],
)
def test_a_dimension_says_its_rows_and_columns(
    dimension: WidgetDimension, rows: int, cols: int, k_sized: bool
) -> None:
    """A k-sized one takes a row as its least."""
    assert dimension.rows == rows
    assert dimension.cols == cols
    assert dimension.is_k_sized == k_sized


def test_every_dimension_has_a_size() -> None:
    """Rows and columns from one to three."""
    for dimension in WidgetDimension:
        assert dimension.rows in (1, 2, 3)
        assert dimension.cols in (1, 2, 3)


def test_a_geometry_moves_to_another_row() -> None:
    """The rest stays, and it is kept as it is."""
    geometry = WidgetGeometry(row=1, col=2, dimension=WidgetDimension.DIM_1x1)

    assert geometry.with_row(4) == WidgetGeometry(
        row=4, col=2, dimension=WidgetDimension.DIM_1x1
    )
    assert stored(geometry) == {"row": 1, "col": 2, "dimension": "Dim-1x1"}
    assert stored_and_read_back(geometry) == geometry


def test_every_type_of_widget_has_its_constraints() -> None:
    """For both kinds of screen."""
    assert set(WIDGET_CONSTRAINTS) == set(WidgetType)
    for constraints in WIDGET_CONSTRAINTS.values():
        assert set(constraints.allowed_dimensions) == set(HomeTabTarget)
        small = constraints.allowed_dimensions[HomeTabTarget.SMALL_SCREEN]
        assert all(dimension.cols == 1 for dimension in small)


def test_a_widget_may_need_features_of_the_user_and_the_workspace() -> None:
    """All of them on."""
    constraints = WidgetTypeConstraints(
        allowed_dimensions={},
        only_for_workspace_features=[WorkspaceFeature.HABITS],
        only_for_user_features=[UserFeature.GAMIFICATION],
    )

    assert constraints.is_allowed_for(
        {UserFeature.GAMIFICATION: True}, {WorkspaceFeature.HABITS: True}
    )
    assert not constraints.is_allowed_for(
        {UserFeature.GAMIFICATION: False}, {WorkspaceFeature.HABITS: True}
    )
    assert not constraints.is_allowed_for({UserFeature.GAMIFICATION: True}, {})


def test_a_widget_with_no_needs_is_allowed_for_anyone() -> None:
    """Whatever is on."""
    assert WIDGET_CONSTRAINTS[WidgetType.MOTD].is_allowed_for({}, {})
