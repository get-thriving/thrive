"""Builders for the life plan of a `World`: aspects, chapters and goals."""

from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect, AspectRepository
from jupiter.core.apps.life_plan.sub.aspects.use_case.create import (
    AspectCreateArgs,
    AspectCreateUseCase,
)
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.create import (
    ChapterCreateArgs,
    ChapterCreateUseCase,
)
from jupiter.core.apps.life_plan.sub.goals.name import GoalName
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.goals.use_case.create import (
    GoalCreateArgs,
    GoalCreateUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def the_root_aspect(
    world: World, workspace_ref_id: EntityId | None = None
) -> Aspect:
    """The aspect signing up made, the root of a workspace's life plan."""
    async with world.uow() as uow:
        life_plan = await uow.get_for(LifePlan).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )
        return await uow.get(AspectRepository).load_root_aspect(life_plan.ref_id)


async def an_aspect(
    world: World,
    name: str = "Health",
    *,
    parent: Aspect | None = None,
    as_user: EntityId | None = None,
) -> Aspect:
    """An aspect under another one, the root by default."""
    parent = parent or await the_root_aspect(world)
    result = await world.execute(
        AspectCreateUseCase,
        AspectCreateArgs(parent_aspect_ref_id=parent.ref_id, name=AspectName(name)),
        as_user=as_user,
    )
    return result.new_aspect


async def a_chapter(
    world: World,
    aspect: Aspect,
    name: str = "University",
    *,
    as_user: EntityId | None = None,
) -> Chapter:
    """A chapter of an aspect, from the start of life to its end."""
    result = await world.execute(
        ChapterCreateUseCase,
        ChapterCreateArgs(
            name=ChapterName(name),
            aspect_ref_id=aspect.ref_id,
            start_date=PartialDate.from_start(),
            end_date=PartialDate.from_end(),
        ),
        as_user=as_user,
    )
    return result.new_chapter


async def a_goal(
    world: World,
    aspect: Aspect,
    name: str = "Run a marathon",
    *,
    parent: Goal | None = None,
    as_user: EntityId | None = None,
) -> Goal:
    """A goal of an aspect, under another goal if one is given."""
    result = await world.execute(
        GoalCreateUseCase,
        GoalCreateArgs(
            name=GoalName(name),
            aspect_ref_id=aspect.ref_id,
            parent_goal_ref_id=parent.ref_id if parent is not None else None,
        ),
        as_user=as_user,
    )
    return result.new_goal
