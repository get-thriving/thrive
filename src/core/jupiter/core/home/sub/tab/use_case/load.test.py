"""Tests for loading a home tab."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.home.sub.tab.root import HomeTab
from jupiter.core.home.sub.tab.use_case.archive import (
    HomeTabArchiveArgs,
    HomeTabArchiveUseCase,
)
from jupiter.core.home.sub.tab.use_case.load import (
    HomeTabLoadArgs,
    HomeTabLoadResult,
    HomeTabLoadUseCase,
)
from jupiter.core.home.sub.widget.use_case.archive import (
    HomeWidgetArchiveArgs,
    HomeWidgetArchiveUseCase,
)
from jupiter.core.home.testing.builders import a_tab, a_widget
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    tab: HomeTab,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> HomeTabLoadResult:
    return await world.execute(
        HomeTabLoadUseCase,
        HomeTabLoadArgs(ref_id=tab.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_tab_comes_with_its_widgets(world: World) -> None:
    """Not the ones archived from it."""
    tab = await a_tab(world)
    kept = await a_widget(world, tab)
    gone = await a_widget(world, tab, col=1)
    await world.execute(
        HomeWidgetArchiveUseCase, HomeWidgetArchiveArgs(ref_id=gone.ref_id)
    )

    result = await _load(world, tab)

    assert result.tab.ref_id == tab.ref_id
    assert {w.ref_id for w in result.widgets} == {kept.ref_id}
    archived = await _load(world, tab, allow_archived=True)
    assert {w.ref_id for w in archived.widgets} == {kept.ref_id}


async def test_an_archived_tab_only_when_asked(world: World) -> None:
    """It is not found otherwise."""
    tab = await a_tab(world)
    await world.execute(HomeTabArchiveUseCase, HomeTabArchiveArgs(ref_id=tab.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, tab)
    assert (await _load(world, tab, allow_archived=True)).tab.archived


async def test_an_archived_tab_comes_with_its_widgets(world: World) -> None:
    """Archived along with it."""
    tab = await a_tab(world)
    widget = await a_widget(world, tab)
    await world.execute(HomeTabArchiveUseCase, HomeTabArchiveArgs(ref_id=tab.ref_id))

    result = await _load(world, tab, allow_archived=True)

    assert [w.ref_id for w in result.widgets] == [widget.ref_id]


async def test_another_user_cannot_load_a_tab(world: World) -> None:
    """It is not theirs."""
    tab = await a_tab(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, tab, as_user=bob)
