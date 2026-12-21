"""Tests for the use case that removes a home widget."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.widget.use_case.remove import (
    HomeWidgetRemoveArgs,
    HomeWidgetRemoveUseCase,
)
from jupiter.core.home.testing.builders import (
    a_tab,
    a_widget,
    stored_tab,
    stored_widget,
)
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_widget_leaves_its_tab(world: World) -> None:
    """Its place is free again."""
    tab = await a_tab(world)
    widget = await a_widget(world, tab)
    other = await a_widget(world, tab, col=1)

    await world.execute(
        HomeWidgetRemoveUseCase, HomeWidgetRemoveArgs(ref_id=widget.ref_id)
    )

    placement = (await stored_tab(world, tab)).widget_placement
    assert [s.ref_id for s in placement.sections] == [other.ref_id]
    with pytest.raises(EntityNotFoundError):
        await stored_widget(world, widget)
    assert (await a_widget(world, tab)).ref_id != widget.ref_id


async def test_only_the_owner_removes_a_widget(world: World) -> None:
    """Another user is refused."""
    tab = await a_tab(world)
    widget = await a_widget(world, tab)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            HomeWidgetRemoveUseCase,
            HomeWidgetRemoveArgs(ref_id=widget.ref_id),
            as_user=bob,
        )

    assert not (await stored_widget(world, widget)).archived
