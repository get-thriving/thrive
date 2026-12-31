"""Builders for time plans, their activities and questions, in a `World`."""

from typing import Any

from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
    plan_chores,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
    plan_habits,
)
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.life_plan_links import (
    TimePlanAspectLink,
    TimePlanChapterLink,
    TimePlanGoalLink,
)
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.question.root import TimePlanQuestion
from jupiter.core.apps.time_plans.sub.question.use_case.create import (
    TimePlanQuestionCreateArgs,
    TimePlanQuestionCreateUseCase,
)
from jupiter.core.apps.time_plans.use_case.associate_with_big_plans import (
    TimePlanAssociateWithBigPlansArgs,
    TimePlanAssociateWithBigPlansUseCase,
)
from jupiter.core.apps.time_plans.use_case.associate_with_inbox_tasks import (
    TimePlanAssociateWithInboxTasksArgs,
    TimePlanAssociateWithInboxTasksUseCase,
)
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateResult,
    TimePlanCreateUseCase,
)
from jupiter.core.apps.time_plans.use_case.gen_for_time_plan import (
    TimePlanGenForTimePlanArgs,
    TimePlanGenForTimePlanUseCase,
)
from jupiter.core.apps.time_plans.use_case.update_settings import (
    TimePlanUpdateSettingsArgs,
    TimePlanUpdateSettingsUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo, plan_todos
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction

_MUST_DO = TimePlanActivityFeasability.MUST_DO
_FINISH = TimePlanActivityKind.FINISH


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


async def a_time_plan_with_its_note(
    world: World,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    right_now: str = "2026-06-15",
    *,
    as_user: EntityId | None = None,
) -> TimePlanCreateResult:
    """A new time plan made by hand, and the note it is written in."""
    return await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(right_now=ADate.from_str(right_now), period=period),
        as_user=as_user,
    )


async def a_time_plan(
    world: World,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    right_now: str = "2026-06-15",
    *,
    as_user: EntityId | None = None,
) -> TimePlan:
    """A new time plan made by hand, weekly for the tests' day by default."""
    result = await a_time_plan_with_its_note(world, period, right_now, as_user=as_user)
    return result.new_time_plan


async def a_generated_time_plan(
    world: World,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    as_user: EntityId | None = None,
) -> TimePlan:
    """The time plan generating a period for the tests' day makes, with its task."""
    await world.execute(
        TimePlanGenForTimePlanUseCase,
        TimePlanGenForTimePlanArgs(
            right_now=world.time.get_current_date(), period=[period]
        ),
        as_user=as_user,
    )
    async with world.uow() as uow:
        domain = await uow.get_for(TimePlanDomain).load_by_parent(
            await _workspace_of(world, as_user)
        )
        (time_plan,) = [
            time_plan
            for time_plan in await uow.get_for(TimePlan).find_all(domain.ref_id)
            if time_plan.source == TimePlanSource.GENERATED
            and time_plan.period == period
        ]
    return time_plan


async def _workspace_of(world: World, user_ref_id: EntityId | None) -> EntityId:
    if user_ref_id is None:
        return world.workspace_ref_id
    async with world.uow() as uow:
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user_ref_id)
    return link.workspace_ref_id


def time_plan_link(time_plan: TimePlan) -> EntityLink:
    """The link to a time plan, as what hangs off it refers to it."""
    return EntityLink.std(NamedEntityTag.TIME_PLAN.value, time_plan.ref_id)


def activity_link(activity: TimePlanActivity) -> EntityLink:
    """The link to a time plan activity."""
    return EntityLink.std(NamedEntityTag.TIME_PLAN_ACTIVITY.value, activity.ref_id)


async def the_time_plan_domain(
    world: World, workspace_ref_id: EntityId | None = None
) -> TimePlanDomain:
    """The time plan settings of a workspace, the world's by default."""
    async with world.uow() as uow:
        return await uow.get_for(TimePlanDomain).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )


async def load_time_plan(world: World, time_plan: TimePlan) -> TimePlan:
    """A time plan as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(TimePlan).load_by_id(
            time_plan.ref_id, allow_archived=True
        )


async def time_plans_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> list[TimePlan]:
    """The time plans of a workspace, archived ones too, oldest first."""
    domain = await the_time_plan_domain(world, workspace_ref_id)
    async with world.uow() as uow:
        time_plans = await uow.get_for(TimePlan).find_all(
            domain.ref_id, allow_archived=True
        )
    return sorted(time_plans, key=lambda time_plan: time_plan.ref_id.as_int())


async def note_of(world: World, time_plan: TimePlan) -> Note:
    """The note a time plan is written in, archived or not."""
    async with world.uow() as uow:
        note = await uow.get(NoteRepository).load_optional_for_owner(
            time_plan_link(time_plan), allow_archived=True
        )
    assert note is not None
    return note


async def activities_of(world: World, time_plan: TimePlan) -> list[TimePlanActivity]:
    """The activities of a time plan, archived ones too, oldest first."""
    async with world.uow() as uow:
        activities = await uow.get_for(TimePlanActivity).find_all(
            time_plan.ref_id, allow_archived=True
        )
    return sorted(activities, key=lambda activity: activity.ref_id.as_int())


async def load_activity(world: World, activity: TimePlanActivity) -> TimePlanActivity:
    """An activity as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(TimePlanActivity).load_by_id(
            activity.ref_id, allow_archived=True
        )


async def life_plan_links_of(
    world: World, time_plan: TimePlan
) -> tuple[list[EntityId], list[EntityId], list[EntityId]]:
    """The chapters, aspects and goals a time plan links to, each sorted."""
    async with world.uow() as uow:
        chapters = await uow.get_for_record(TimePlanChapterLink).find_all(
            time_plan.ref_id
        )
        aspects = await uow.get_for_record(TimePlanAspectLink).find_all(
            time_plan.ref_id
        )
        goals = await uow.get_for_record(TimePlanGoalLink).find_all(time_plan.ref_id)
    return (
        sorted((link.chapter_ref_id for link in chapters), key=EntityId.as_int),
        sorted((link.aspect_ref_id for link in aspects), key=EntityId.as_int),
        sorted((link.goal_ref_id for link in goals), key=EntityId.as_int),
    )


async def a_question(
    world: World,
    name: str = "What went well?",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    as_user: EntityId | None = None,
) -> TimePlanQuestion:
    """A new question asked when writing a time plan of a period."""
    result = await world.execute(
        TimePlanQuestionCreateUseCase,
        TimePlanQuestionCreateArgs(name=EntityName(name), period=period),
        as_user=as_user,
    )
    return result.new_time_plan_question


async def plan_inbox_tasks(
    world: World,
    time_plan: TimePlan,
    *inbox_task_ref_ids: EntityId,
    kind: TimePlanActivityKind = _FINISH,
    feasability: TimePlanActivityFeasability = _MUST_DO,
    override_existing_dates: bool = False,
    as_user: EntityId | None = None,
) -> list[TimePlanActivity]:
    """Put inbox tasks in a time plan, and give the activities made."""
    result = await world.execute(
        TimePlanAssociateWithInboxTasksUseCase,
        TimePlanAssociateWithInboxTasksArgs(
            ref_id=time_plan.ref_id,
            inbox_task_ref_ids=list(inbox_task_ref_ids),
            override_existing_dates=override_existing_dates,
            kind=kind,
            feasability=feasability,
        ),
        as_user=as_user,
    )
    return result.new_time_plan_activities


async def plan_big_plans(
    world: World,
    time_plan: TimePlan,
    *big_plan_ref_ids: EntityId,
    kind: TimePlanActivityKind = TimePlanActivityKind.MAKE_PROGRESS,
    feasability: TimePlanActivityFeasability = _MUST_DO,
    override_existing_dates: bool = False,
    as_user: EntityId | None = None,
) -> list[TimePlanActivity]:
    """Put big plans in a time plan, and give the activities made."""
    result = await world.execute(
        TimePlanAssociateWithBigPlansUseCase,
        TimePlanAssociateWithBigPlansArgs(
            ref_id=time_plan.ref_id,
            big_plan_ref_ids=list(big_plan_ref_ids),
            override_existing_dates=override_existing_dates,
            kind=kind,
            feasability=feasability,
        ),
        as_user=as_user,
    )
    return result.new_time_plan_activities


def settings_args(**changes: Any) -> TimePlanUpdateSettingsArgs:
    """Time plan settings changing only what is given."""
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in (
            "periods",
            "generation_approach",
            "generation_in_advance_days",
            "planning_task_eisen",
            "planning_task_difficulty",
            "include_aspects_in_note",
            "include_goals_in_note",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    return TimePlanUpdateSettingsArgs(**actions)


async def change_settings(
    world: World, *, as_user: EntityId | None = None, **changes: Any
) -> None:
    """Change the time plan settings of a workspace."""
    await world.execute(
        TimePlanUpdateSettingsUseCase, settings_args(**changes), as_user=as_user
    )


async def planning_tasks_of(world: World, time_plan: TimePlan) -> list[InboxTask]:
    """The planning tasks of a time plan, archived ones too."""
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=time_plan_link(time_plan), allow_archived=True
        )


TARGET_KINDS_AND_FEATURES: list[tuple[str, WorkspaceFeature]] = [
    (NamedEntityTag.TODO_TASK.value, WorkspaceFeature.TODO_TASK),
    (NamedEntityTag.HABIT.value, WorkspaceFeature.HABITS),
    (NamedEntityTag.HABIT_STACK.value, WorkspaceFeature.HABITS),
    (NamedEntityTag.CHORE.value, WorkspaceFeature.CHORES),
    (NamedEntityTag.CHORE_STACK.value, WorkspaceFeature.CHORES),
]
"""The kinds of target planned one at a time, with the feature each needs."""


async def plan_a_target_of_kind(
    world: World, plan: TimePlan, kind: str
) -> TimePlanActivity:
    """Plan something of a kind in TARGET_KINDS_AND_FEATURES; its activity.

    A stack has one daily member.
    """
    daily = RecurringTaskPeriod.DAILY
    if kind == NamedEntityTag.TODO_TASK.value:
        await plan_todos(world, plan.ref_id, (await a_todo(world)).new_todo_task)
    elif kind == NamedEntityTag.HABIT.value:
        await plan_habits(
            world, plan.ref_id, await a_habit(world, "Read", period=daily)
        )
    elif kind == NamedEntityTag.HABIT_STACK.value:
        habit = await a_habit(world, "Read", period=daily)
        await plan_habit_stacks(
            world,
            plan.ref_id,
            await a_habit_stack(world, "Morning routine", habit, period=daily),
        )
    elif kind == NamedEntityTag.CHORE.value:
        await plan_chores(world, plan.ref_id, await a_chore(world))
    else:
        chore = await a_chore(world)
        await plan_chore_stacks(
            world, plan.ref_id, await a_chore_stack(world, "Cleaning", chore)
        )
    [activity] = [
        a for a in await activities_of(world, plan) if a.target.the_type == kind
    ]
    return activity
