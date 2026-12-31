"""Tests for moving and resizing a home widget."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.widget.root import HomeWidget
from jupiter.core.home.sub.widget.use_case.move_and_resize import (
    HomeWidgetMoveAndResizeArgs,
    HomeWidgetMoveAndResizeUseCase,
)
from jupiter.core.home.testing.builders import (
    a_tab,
    a_widget,
    stored_tab,
    stored_widget,
)
from jupiter.core.home.widget import WidgetDimension, WidgetGeometry
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _move(
    world: World,
    widget: HomeWidget,
    row: int,
    col: int,
    dimension: WidgetDimension = WidgetDimension.DIM_1x1,
    *,
    as_user: EntityId | None = None,
) -> None:
    await world.execute(
        HomeWidgetMoveAndResizeUseCase,
        HomeWidgetMoveAndResizeArgs(
            ref_id=widget.ref_id, row=row, col=col, dimension=dimension
        ),
        as_user=as_user,
    )


async def test_the_widget_and_its_place_on_the_tab_move(world: World) -> None:
    """Together."""
    tab = await a_tab(world)
    widget = await a_widget(world, tab)

    await _move(world, widget, 1, 2, WidgetDimension.DIM_1x1)

    geometry = WidgetGeometry(row=1, col=2, dimension=WidgetDimension.DIM_1x1)
    assert (await stored_widget(world, widget)).geometry == geometry
    placement = (await stored_tab(world, tab)).widget_placement
    assert [s.geometry for s in placement.sections] == [geometry]


async def test_a_widget_cannot_move_onto_another(world: World) -> None:
    """Nor to a size its type does not allow; nothing moves."""
    tab = await a_tab(world)
    widget = await a_widget(world, tab)
    await a_widget(world, tab, col=1)

    with pytest.raises(InputValidationError, match="overlaps"):
        await _move(world, widget, 0, 1)
    with pytest.raises(InputValidationError, match="not allowed"):
        await _move(world, widget, 0, 0, WidgetDimension.DIM_3x3)

    assert (await stored_widget(world, widget)).geometry == widget.geometry


async def test_only_the_owner_moves_a_widget(world: World) -> None:
    """Another user is refused."""
    widget = await a_widget(world, await a_tab(world))
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _move(world, widget, 2, 2, as_user=bob)
