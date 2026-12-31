"""Tests for changing the properties of a home widget."""

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.widget.properties.empty import EmptyHomeWidgetProperties
from jupiter.core.home.sub.widget.properties.key_habits_streaks import (
    KeyHabitsStreaksHomeWidgetProperties,
)
from jupiter.core.home.sub.widget.properties.one_of import OneOfHomeWidgetProperties
from jupiter.core.home.sub.widget.root import HomeWidget
from jupiter.core.home.sub.widget.use_case.update_properties import (
    HomeWidgetUpdatePropertiesArgs,
    HomeWidgetUpdatePropertiesUseCase,
)
from jupiter.core.home.testing.builders import a_tab, a_widget, stored_widget
from jupiter.core.home.widget import WidgetType
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _update(
    world: World,
    widget: HomeWidget,
    properties: OneOfHomeWidgetProperties,
    *,
    as_user: EntityId | None = None,
) -> None:
    await world.execute(
        HomeWidgetUpdatePropertiesUseCase,
        HomeWidgetUpdatePropertiesArgs(ref_id=widget.ref_id, properties=properties),
        as_user=as_user,
    )


async def test_the_habits_of_a_widget_change(world: World) -> None:
    """In the order given."""
    widget = await a_widget(world, await a_tab(world), WidgetType.KEY_HABITS_STREAKS)
    first = await a_habit(world, "Run")
    second = await a_habit(world, "Read")
    properties = KeyHabitsStreaksHomeWidgetProperties.new([second.ref_id, first.ref_id])

    await _update(world, widget, properties)

    assert (await stored_widget(world, widget)).properties == properties


async def test_the_properties_must_fit_and_be_readable(world: World) -> None:
    """Of the widget's type, about habits its user can read."""
    widget = await a_widget(world, await a_tab(world), WidgetType.KEY_HABITS_STREAKS)
    bob = await another_user(world, "Bob")
    bobs_habit = await a_habit(world, as_user=bob)

    with pytest.raises(InputValidationError, match="does not take"):
        await _update(world, widget, EmptyHomeWidgetProperties.new())
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            widget,
            KeyHabitsStreaksHomeWidgetProperties.new([bobs_habit.ref_id]),
        )


async def test_only_the_owner_changes_a_widget(world: World) -> None:
    """Another user is refused."""
    widget = await a_widget(world, await a_tab(world), WidgetType.KEY_HABITS_STREAKS)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world, widget, KeyHabitsStreaksHomeWidgetProperties.new([]), as_user=bob
        )
