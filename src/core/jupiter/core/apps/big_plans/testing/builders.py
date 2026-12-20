"""Builders for big plans and their milestones, in a `World`."""

from typing import Any

from jupiter.core.apps.big_plans.name import BigPlanName
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.stats import BigPlanStatsRepository
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.apps.big_plans.sub.milestones.use_case.create import (
    BigPlanMilestoneCreateArgs,
    BigPlanMilestoneCreateUseCase,
)
from jupiter.core.apps.big_plans.use_case.create import (
    BigPlanCreateArgs,
    BigPlanCreateUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_big_plan import (
    TimeEventInDayBlockCreateForBigPlanArgs,
    TimeEventInDayBlockCreateForBigPlanUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def big_plan_create_args(
    name: str = "Move house", **overrides: Any
) -> BigPlanCreateArgs:
    """What the WebUI sends for a new big plan: no dates, no time plan, unless asked."""
    fields: dict[str, Any] = {
        "name": BigPlanName(name),
        "time_plan_ref_id": None,
        "time_plan_activity_kind": None,
        "time_plan_activity_feasability": None,
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "actionable_date": None,
        "due_date": None,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return BigPlanCreateArgs(**fields)


async def a_big_plan(
    world: World,
    name: str = "Move house",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> BigPlan:
    """A new big plan of a user."""
    result = await world.execute(
        BigPlanCreateUseCase, big_plan_create_args(name, **overrides), as_user=as_user
    )
    return result.new_big_plan


async def a_milestone(
    world: World,
    big_plan_ref_id: EntityId,
    date: str = "2026-07-01",
    name: str = "Boxes packed",
    *,
    as_user: EntityId | None = None,
) -> BigPlanMilestone:
    """A new milestone of a big plan, with the full days block it is shown by."""
    result = await world.execute(
        BigPlanMilestoneCreateUseCase,
        BigPlanMilestoneCreateArgs(
            big_plan_ref_id=big_plan_ref_id,
            date=ADate.from_str(date),
            name=EntityName(name),
        ),
        as_user=as_user,
    )
    return result.new_big_plan_milestone


async def a_time_block(
    world: World, big_plan_ref_id: EntityId, *, as_user: EntityId | None = None
) -> None:
    """An hour put aside for a big plan, in the morning of the tests' day."""
    await world.execute(
        TimeEventInDayBlockCreateForBigPlanUseCase,
        TimeEventInDayBlockCreateForBigPlanArgs(
            big_plan_ref_id=big_plan_ref_id,
            start_date=world.time.get_current_date(),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
        as_user=as_user,
    )


def big_plan_link(big_plan: BigPlan) -> EntityLink:
    """The link to a big plan, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id)


def milestone_link(milestone: BigPlanMilestone) -> EntityLink:
    """The link to a milestone, its full days block is owned by."""
    return EntityLink.std(NamedEntityTag.BIG_PLAN_MILESTONE.value, milestone.ref_id)


async def a_dressed_up_big_plan(world: World) -> tuple[BigPlan, BigPlanMilestone]:
    """A published big plan with a milestone, a time block, and all else it can own."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await a_time_block(world, big_plan.ref_id)
    await dress_up(world, big_plan_link(big_plan), publish=True)
    return big_plan, milestone


async def a_weekly_time_plan(
    world: World, *, as_user: EntityId | None = None
) -> EntityId:
    """A new weekly time plan, for the week of the tests' day, and its id."""
    result = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=world.time.get_current_date(),
            period=RecurringTaskPeriod.WEEKLY,
        ),
        as_user=as_user,
    )
    return result.new_time_plan.ref_id


async def what_else_hangs_off(world: World, big_plan: BigPlan) -> dict[str, list[bool]]:
    """Whether what only a big plan has is archived, by kind, removed ones left out.

    Its milestones and their full days blocks, its own time blocks, the time
    plan activities that point at it, and its stats (never archived, so False).
    """
    async with world.uow() as uow:
        milestones = await uow.get_for(BigPlanMilestone).find_all_generic(
            parent_ref_id=big_plan.ref_id, allow_archived=True
        )
        milestone_blocks = (
            await uow.get_for(TimeEventFullDaysBlock).find_all_generic(
                parent_ref_id=None,
                allow_archived=True,
                owner=[milestone_link(m) for m in milestones],
            )
            if milestones
            else []
        )
        time_blocks = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=big_plan_link(big_plan)
        )
        activities = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=None, allow_archived=True, target=big_plan_link(big_plan)
        )
        stats = await uow.get(BigPlanStatsRepository).find_all(big_plan.ref_id)
    return {
        "milestones": [it.archived for it in milestones],
        "milestone_blocks": [it.archived for it in milestone_blocks],
        "time_blocks": [it.archived for it in time_blocks],
        "time_plan_activities": [it.archived for it in activities],
        "stats": [False for _ in stats],
    }


async def the_block_of(
    world: World, milestone: BigPlanMilestone
) -> TimeEventFullDaysBlock:
    """The full days block that shows a milestone, archived or not."""
    async with world.uow() as uow:
        blocks = await uow.get_for(TimeEventFullDaysBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=milestone_link(milestone)
        )
    assert len(blocks) == 1, blocks
    return blocks[0]


async def put_in_status(
    world: World, big_plan: BigPlan, status: BigPlanStatus
) -> BigPlan:
    """Move a big plan to a status in storage, at the world's time."""
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(
            big_plan.ref_id, allow_archived=True
        )
        return await uow.get_for(BigPlan).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(status),
                aspect_ref_id=UpdateAction.do_nothing(),
                chapter_ref_id=UpdateAction.do_nothing(),
                goal_ref_id=UpdateAction.do_nothing(),
                is_key=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
                dependency_ref_ids=UpdateAction.do_nothing(),
            )
        )
