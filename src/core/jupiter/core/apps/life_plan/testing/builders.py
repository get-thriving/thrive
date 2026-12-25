"""Builders for the life plan of a `World`: aspects, chapters, goals and the rest."""

from typing import Any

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
from jupiter.core.apps.life_plan.sub.milestones.name import MilestoneName
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.create import (
    MilestoneCreateArgs,
    MilestoneCreateUseCase,
)
from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.use_case.create_draft import (
    VisionCreateDraftArgs,
    VisionCreateDraftUseCase,
)
from jupiter.core.apps.life_plan.sub.visions.use_case.mark_draft_as_active import (
    VisionMarkDraftAsActiveArgs,
    VisionMarkDraftAsActiveUseCase,
)
from jupiter.core.apps.life_plan.use_case.update_eval_settings import (
    LifePlanUpdateEvalSettingsArgs,
    LifePlanUpdateEvalSettingsUseCase,
)
from jupiter.core.common.sub.access.testing.builders import workspace_of
from jupiter.core.common.sub.inbox_tasks import parent_link_namespace
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import paragraph
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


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
    if parent is None:
        parent = await the_root_aspect(
            world, await workspace_of(world, as_user) if as_user else None
        )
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
    start: PartialDate | None = None,
    end: PartialDate | None = None,
    as_user: EntityId | None = None,
) -> Chapter:
    """A chapter of an aspect, from the start of life to its end by default."""
    result = await world.execute(
        ChapterCreateUseCase,
        ChapterCreateArgs(
            name=ChapterName(name),
            aspect_ref_id=aspect.ref_id,
            start_date=start or PartialDate.from_start(),
            end_date=end or PartialDate.from_end(),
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


async def the_life_plan(
    world: World, workspace_ref_id: EntityId | None = None
) -> LifePlan:
    """The life plan of a workspace, as stored now."""
    async with world.uow() as uow:
        return await uow.get_for(LifePlan).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )


async def load_aspect(world: World, aspect: Aspect) -> Aspect:
    """An aspect as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(Aspect).load_by_id(aspect.ref_id, allow_archived=True)


async def a_milestone(
    world: World,
    aspect: Aspect,
    name: str = "Graduation",
    date: str = "2012-06-30",
    *,
    as_user: EntityId | None = None,
) -> Milestone:
    """A milestone of an aspect, on a day."""
    result = await world.execute(
        MilestoneCreateUseCase,
        MilestoneCreateArgs(
            name=MilestoneName(name),
            date=ADate.from_str(date),
            aspect_ref_id=aspect.ref_id,
        ),
        as_user=as_user,
    )
    return result.new_milestone


async def a_vision(world: World, *, as_user: EntityId | None = None) -> Vision:
    """A new draft vision, with its note."""
    result = await world.execute(
        VisionCreateDraftUseCase, VisionCreateDraftArgs(), as_user=as_user
    )
    return result.vision


async def write_the_vision(world: World, note: Note, text: str) -> None:
    """Write a paragraph as all of the note of a vision."""
    async with world.uow() as uow:
        stored = await uow.get_for(Note).load_by_id(note.ref_id)
        await uow.get_for(Note).save(
            stored.update(
                world.domain_context(),
                content=UpdateAction.change_to([paragraph(text)]),
            )
        )


async def an_active_vision(
    world: World, text: str = "Live well", *, as_user: EntityId | None = None
) -> Vision:
    """A vision drafted, written and made the active one."""
    result = await world.execute(
        VisionCreateDraftUseCase, VisionCreateDraftArgs(), as_user=as_user
    )
    await write_the_vision(world, result.note, text)
    await world.execute(
        VisionMarkDraftAsActiveUseCase,
        VisionMarkDraftAsActiveArgs(ref_id=result.vision.ref_id),
        as_user=as_user,
    )
    async with world.uow() as uow:
        return await uow.get_for(Vision).load_by_id(result.vision.ref_id)


def eval_settings_args(**changes: Any) -> LifePlanUpdateEvalSettingsArgs:
    """Life plan eval settings changing only what is given."""
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in (
            "eval_periods",
            "eval_approach",
            "eval_task_eisen",
            "eval_task_difficulty",
            "eval_task_generation_in_advance_days",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    return LifePlanUpdateEvalSettingsArgs(**actions)


async def change_eval_settings(
    world: World, *, as_user: EntityId | None = None, **changes: Any
) -> None:
    """Change how the life plan of a workspace is evaluated."""
    await world.execute(
        LifePlanUpdateEvalSettingsUseCase,
        eval_settings_args(**changes),
        as_user=as_user,
    )


async def eval_tasks_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> list[InboxTask]:
    """The life plan eval tasks of a workspace, archived ones too."""
    async with world.uow() as uow:
        collection = await uow.get_for(InboxTaskCollection).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )
        return await uow.get(InboxTaskRepository).find_all_for_parent_link_namespaces(
            parent_ref_id=collection.ref_id,
            allow_archived=True,
            parent_link_namespaces=[parent_link_namespace.LIFE_PLAN_EVAL],
        )
