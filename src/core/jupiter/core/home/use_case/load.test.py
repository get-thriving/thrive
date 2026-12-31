"""Tests for loading the home page of a workspace."""

from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.tab.use_case.archive import (
    HomeTabArchiveArgs,
    HomeTabArchiveUseCase,
)
from jupiter.core.home.sub.widget.use_case.archive import (
    HomeWidgetArchiveArgs,
    HomeWidgetArchiveUseCase,
)
from jupiter.core.home.testing.builders import a_tab, a_widget, home_config_of
from jupiter.core.home.use_case.load import (
    HomeConfigLoadArgs,
    HomeConfigLoadResult,
    HomeConfigLoadUseCase,
)
from jupiter.core.home.widget import WIDGET_CONSTRAINTS
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World, *, as_user: EntityId | None = None
) -> HomeConfigLoadResult:
    return await world.execute(
        HomeConfigLoadUseCase, HomeConfigLoadArgs(), as_user=as_user
    )


async def test_a_new_workspace_has_an_empty_home(world: World) -> None:
    """With the constraints of every widget."""
    result = await _load(world)

    assert result.home_config == await home_config_of(world)
    assert result.tabs == []
    assert result.widgets == []
    assert result.widget_constraints == WIDGET_CONSTRAINTS


async def test_the_live_tabs_and_widgets_are_loaded(world: World) -> None:
    """Not the archived ones."""
    tab = await a_tab(world)
    gone_tab = await a_tab(world, "Old")
    widget = await a_widget(world, tab)
    gone_widget = await a_widget(world, tab, col=1)
    await a_widget(world, gone_tab)
    await world.execute(
        HomeWidgetArchiveUseCase, HomeWidgetArchiveArgs(ref_id=gone_widget.ref_id)
    )
    await world.execute(
        HomeTabArchiveUseCase, HomeTabArchiveArgs(ref_id=gone_tab.ref_id)
    )

    result = await _load(world)

    assert [t.ref_id for t in result.tabs] == [tab.ref_id]
    assert [w.ref_id for w in result.widgets] == [widget.ref_id]


async def test_each_user_sees_their_own_home(world: World) -> None:
    """Not the tabs of another."""
    await a_tab(world)
    bob = await another_user(world, "Bob")
    bobs = await a_tab(world, "Bob's", as_user=bob)

    result = await _load(world, as_user=bob)

    assert [t.ref_id for t in result.tabs] == [bobs.ref_id]
