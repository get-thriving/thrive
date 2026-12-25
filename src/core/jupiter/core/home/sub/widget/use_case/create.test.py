"""Tests for putting a widget on a home tab."""

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.widget.properties.key_habits_streaks import (
    KeyHabitsStreaksHomeWidgetProperties,
)
from jupiter.core.home.testing.builders import a_tab, a_widget, stored_tab
from jupiter.core.home.widget import WidgetDimension, WidgetType
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_widget_is_placed_on_its_tab(world: World) -> None:
    """With the properties it is given."""
    tab = await a_tab(world)
    habit = await a_habit(world)
    properties = KeyHabitsStreaksHomeWidgetProperties.new([habit.ref_id])

    widget = await a_widget(
        world,
        tab,
        WidgetType.KEY_HABITS_STREAKS,
        col=1,
        dimension=WidgetDimension.DIM_2x1,
        properties=properties,
    )

    placement = (await stored_tab(world, tab)).widget_placement
    assert widget.properties == properties
    assert widget.home_tab.ref_id == tab.ref_id
    assert [s.ref_id for s in placement.sections] == [widget.ref_id]
    assert isinstance(placement.matrix[1], list)
    assert placement.matrix[1][:2] == [widget.ref_id, widget.ref_id]


async def test_a_widget_must_fit_its_tab(world: World) -> None:
    """Its size, for the screen of the tab, and its place."""
    tab = await a_tab(world)
    small = await a_tab(world, target=HomeTabTarget.SMALL_SCREEN)
    await a_widget(world, tab)

    with pytest.raises(InputValidationError, match="not allowed"):
        await a_widget(world, small, dimension=WidgetDimension.DIM_1x2)
    with pytest.raises(InputValidationError, match="overlaps"):
        await a_widget(world, tab)
    with pytest.raises(InputValidationError):
        await a_widget(world, tab, col=2, dimension=WidgetDimension.DIM_1x2)
    assert len((await stored_tab(world, tab)).widget_placement.sections) == 1


async def test_the_features_of_the_widget_must_be_on(world: World) -> None:
    """A habits widget needs habits."""
    tab = await a_tab(world)
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    with pytest.raises(UnavailableForContextError):
        await a_widget(world, tab, WidgetType.KEY_HABITS_STREAKS)


async def test_the_user_features_of_the_widget_must_be_on(world: World) -> None:
    """A gamification widget needs gamification, which is off at first."""
    tab = await a_tab(world)

    with pytest.raises(UnavailableForContextError, match="gamification"):
        await a_widget(world, tab, WidgetType.GAMIFICATION_OVERVIEW)


async def test_a_widget_shows_only_what_its_user_can_read(world: World) -> None:
    """Not the habits of another user."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")
    bobs_habit = await a_habit(world, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_widget(
            world,
            tab,
            WidgetType.KEY_HABITS_STREAKS,
            properties=KeyHabitsStreaksHomeWidgetProperties.new([bobs_habit.ref_id]),
        )


async def test_only_the_owner_of_the_tab_puts_widgets_on_it(world: World) -> None:
    """Another user is refused."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_widget(world, tab, as_user=bob)
