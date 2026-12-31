"""Tests for loading a home widget."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.widget.root import HomeWidget
from jupiter.core.home.sub.widget.use_case.archive import (
    HomeWidgetArchiveArgs,
    HomeWidgetArchiveUseCase,
)
from jupiter.core.home.sub.widget.use_case.load import (
    HomeWidgetLoadArgs,
    HomeWidgetLoadUseCase,
)
from jupiter.core.home.testing.builders import a_tab, a_widget
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    widget: HomeWidget,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> HomeWidget:
    result = await world.execute(
        HomeWidgetLoadUseCase,
        HomeWidgetLoadArgs(ref_id=widget.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )
    return result.widget


async def test_a_widget_is_loaded(world: World) -> None:
    """As it was made."""
    widget = await a_widget(world, await a_tab(world))

    assert await _load(world, widget) == widget


async def test_an_archived_widget_only_when_asked(world: World) -> None:
    """It is not found otherwise."""
    widget = await a_widget(world, await a_tab(world))
    await world.execute(
        HomeWidgetArchiveUseCase, HomeWidgetArchiveArgs(ref_id=widget.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, widget)
    assert (await _load(world, widget, allow_archived=True)).archived


async def test_another_user_cannot_load_a_widget(world: World) -> None:
    """It is not theirs."""
    widget = await a_widget(world, await a_tab(world))
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, widget, as_user=bob)
