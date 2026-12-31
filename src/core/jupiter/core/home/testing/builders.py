"""Builders for the home tabs and widgets of a `World`."""

from jupiter.core.home.config import HomeConfig
from jupiter.core.home.sub.tab.root import HomeTab
from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.home.sub.tab.use_case.create import (
    HomeTabCreateArgs,
    HomeTabCreateUseCase,
)
from jupiter.core.home.sub.widget.properties.one_of import OneOfHomeWidgetProperties
from jupiter.core.home.sub.widget.root import HomeWidget
from jupiter.core.home.sub.widget.use_case.create import (
    HomeWidgetCreateArgs,
    HomeWidgetCreateUseCase,
)
from jupiter.core.home.widget import WidgetDimension, WidgetType
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName


async def a_tab(
    world: World,
    name: str = "Today",
    *,
    target: HomeTabTarget = HomeTabTarget.BIG_SCREEN,
    as_user: EntityId | None = None,
) -> HomeTab:
    """A home tab."""
    result = await world.execute(
        HomeTabCreateUseCase,
        HomeTabCreateArgs(target=target, name=EntityName(name), icon=None),
        as_user=as_user,
    )
    return result.new_home_tab


async def a_widget(
    world: World,
    tab: HomeTab,
    the_type: WidgetType = WidgetType.MOTD,
    *,
    row: int = 0,
    col: int = 0,
    dimension: WidgetDimension = WidgetDimension.DIM_1x1,
    properties: OneOfHomeWidgetProperties | None = None,
    as_user: EntityId | None = None,
) -> HomeWidget:
    """A widget on a home tab."""
    result = await world.execute(
        HomeWidgetCreateUseCase,
        HomeWidgetCreateArgs(
            home_tab_ref_id=tab.ref_id,
            the_type=the_type,
            row=row,
            col=col,
            dimension=dimension,
            properties=properties,
        ),
        as_user=as_user,
    )
    return result.new_widget


async def stored_tab(world: World, tab: HomeTab) -> HomeTab:
    """The tab as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(HomeTab).load_by_id(tab.ref_id, allow_archived=True)


async def stored_widget(world: World, widget: HomeWidget) -> HomeWidget:
    """The widget as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(HomeWidget).load_by_id(
            widget.ref_id, allow_archived=True
        )


async def home_config_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> HomeConfig:
    """The home config of a workspace, the world's by default."""
    async with world.uow() as uow:
        return await uow.get_for(HomeConfig).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )
