"""Builders for chores and their stacks: valid ones, with what a test cares about given."""

from typing import Any

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.name import ChoreStackName
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.use_case.create import (
    ChoreStackCreateArgs,
    ChoreStackCreateUseCase,
)
from jupiter.core.apps.chores.use_case.create import (
    ChoreCreateArgs,
    ChoreCreateUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.use_case.associate_with_chore_stacks import (
    TimePlanAssociateWithChoreStacksArgs,
    TimePlanAssociateWithChoreStacksUseCase,
)
from jupiter.core.apps.time_plans.use_case.associate_with_chores import (
    TimePlanAssociateWithChoresArgs,
    TimePlanAssociateWithChoresUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import build_scheduling_params
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_chore import (
    TimeEventInDayBlockCreateForChoreArgs,
    TimeEventInDayBlockCreateForChoreUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction


def chore_create_args(**overrides: Any) -> ChoreCreateArgs:
    """A weekly chore with nothing optional set, unless told otherwise."""
    fields: dict[str, Any] = {
        "name": ChoreName("Water the plants"),
        "period": RecurringTaskPeriod.WEEKLY,
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "time_plan_ref_id": None,
        "time_plan_activity_kind": None,
        "time_plan_activity_feasability": None,
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_from_day": None,
        "actionable_from_month": None,
        "due_at_day": None,
        "due_at_month": None,
        "must_do": False,
        "skip_rule": None,
        "start_at_date": None,
        "end_at_date": None,
        "stack_ref_id": None,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return ChoreCreateArgs(**fields)


def chore_gen_params(period: RecurringTaskPeriod) -> RecurringTaskGenParams:
    """Generation parameters for a period, with nothing optional set."""
    return RecurringTaskGenParams(
        period=period,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=None,
    )


def new_chore(**overrides: Any) -> Chore:
    """A weekly chore, as `Chore.new_chore` makes it at the tests' time."""
    fields: dict[str, Any] = {
        "today": ADate.from_timestamp(DEFAULT_TEST_TIME),
        "chore_collection_ref_id": EntityId("1"),
        "aspect_ref_id": EntityId("2"),
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "stack_ref_id": None,
        "name": ChoreName("Water the plants"),
        "is_key": False,
        "gen_params": chore_gen_params(RecurringTaskPeriod.WEEKLY),
        "scheduling_params": build_scheduling_params(None, None, None, Difficulty.EASY),
        "start_at_date": None,
        "end_at_date": None,
        "suspended": False,
        "must_do": False,
    }
    fields.update(overrides)
    return Chore.new_chore(make_domain_context(), **fields)


def update_chore(
    chore: Chore, ctx: DomainContext | None = None, **changes: Any
) -> Chore:
    """Update a chore, changing only what is given, at the tests' time or `ctx`'s."""
    actions: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "aspect_ref_id",
            "chapter_ref_id",
            "goal_ref_id",
            "stack_ref_id",
            "is_key",
            "gen_params",
            "scheduling_params",
            "must_do",
            "start_at_date",
            "end_at_date",
            "suspended",
        )
    }
    for name, value in changes.items():
        actions[name] = UpdateAction.change_to(value)
    return chore.update(ctx or make_domain_context(), **actions)


async def a_chore(
    world: World,
    name: str = "Water the plants",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> Chore:
    """A new weekly chore of a user, with its task for this week made."""
    result = await world.execute(
        ChoreCreateUseCase,
        chore_create_args(name=ChoreName(name), **overrides),
        as_user=as_user,
    )
    return result.new_chore


def chore_stack_create_args(
    name: str = "Saturday cleaning", **overrides: Any
) -> ChoreStackCreateArgs:
    """A weekly stack with no chores and nothing optional set, unless told otherwise."""
    fields: dict[str, Any] = {
        "name": ChoreStackName(name),
        "period": RecurringTaskPeriod.WEEKLY,
        "chore_ref_ids": [],
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
    }
    fields.update(overrides)
    return ChoreStackCreateArgs(**fields)


async def a_chore_stack(
    world: World,
    name: str = "Saturday cleaning",
    *chores: Chore,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> ChoreStack:
    """A new weekly stack of a user, of the chores given."""
    result = await world.execute(
        ChoreStackCreateUseCase,
        chore_stack_create_args(
            name, chore_ref_ids=[c.ref_id for c in chores], **overrides
        ),
        as_user=as_user,
    )
    return result.new_chore_stack


def chore_link(chore: Chore) -> EntityLink:
    """The link to a chore, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)


def chore_stack_link(chore_stack: ChoreStack) -> EntityLink:
    """The link to a chore stack, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.CHORE_STACK.value, chore_stack.ref_id)


async def a_chore_time_block(
    world: World, chore: Chore, *, as_user: EntityId | None = None
) -> None:
    """An hour put aside for a chore, in the morning of the tests' day."""
    await world.execute(
        TimeEventInDayBlockCreateForChoreUseCase,
        TimeEventInDayBlockCreateForChoreArgs(
            chore_ref_id=chore.ref_id,
            start_date=world.time.get_current_date(),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
        as_user=as_user,
    )


async def plan_chores(
    world: World,
    time_plan_ref_id: EntityId,
    *chores: Chore,
    as_user: EntityId | None = None,
) -> None:
    """Put chores in a time plan, as things to finish."""
    await world.execute(
        TimePlanAssociateWithChoresUseCase,
        TimePlanAssociateWithChoresArgs(
            ref_id=time_plan_ref_id,
            chore_ref_ids=[c.ref_id for c in chores],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def plan_chore_stacks(
    world: World,
    time_plan_ref_id: EntityId,
    *chore_stacks: ChoreStack,
    as_user: EntityId | None = None,
) -> None:
    """Put chore stacks in a time plan, as things to finish."""
    await world.execute(
        TimePlanAssociateWithChoreStacksUseCase,
        TimePlanAssociateWithChoreStacksArgs(
            ref_id=time_plan_ref_id,
            chore_stack_ref_ids=[s.ref_id for s in chore_stacks],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def tasks_of(world: World, chore: Chore) -> list[InboxTask]:
    """The inbox tasks of a chore, archived ones too, newest first."""
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=chore_link(chore), allow_archived=True
        )


async def what_else_hangs_off(world: World, owner: EntityLink) -> dict[str, list[bool]]:
    """Whether a chore's or a stack's time blocks and activities are archived.

    The time blocks it owns and the time plan activities that point at it,
    removed ones left out.
    """
    async with world.uow() as uow:
        time_blocks = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=owner
        )
        activities = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=None, allow_archived=True, target=owner
        )
    return {
        "time_blocks": [it.archived for it in time_blocks],
        "time_plan_activities": [it.archived for it in activities],
    }


async def load_chore(world: World, chore: Chore) -> Chore:
    """A chore as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(Chore).load_by_id(chore.ref_id, allow_archived=True)


async def load_chore_stack(world: World, chore_stack: ChoreStack) -> ChoreStack:
    """A chore stack as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(ChoreStack).load_by_id(
            chore_stack.ref_id, allow_archived=True
        )
