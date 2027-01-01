"""Builders for inbox tasks, in a `World` or with no storage."""

from jupiter.core.apps.big_plans.name import BigPlanName
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.use_case.create import (
    BigPlanCreateArgs,
    BigPlanCreateUseCase,
)
from jupiter.core.apps.big_plans.use_case.create_inbox_task import (
    BigPlanCreateInboxTaskArgs,
    BigPlanCreateInboxTaskUseCase,
)
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.use_case.associate_inbox_task_with_plan import (
    TimePlanAssociateInboxTaskWithPlanArgs,
    TimePlanAssociateInboxTaskWithPlanUseCase,
)
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.apps.todo.use_case.create import (
    TodoTaskCreateArgs,
    TodoTaskCreateUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.update_action import UpdateAction


async def inbox_task_collection_ref_id(world: World) -> EntityId:
    """The id of the inbox tasks of the world's workspace."""
    async with world.uow() as uow:
        collection = await uow.get_for(InboxTaskCollection).load_by_parent(
            world.workspace_ref_id
        )
    return collection.ref_id


async def store_todo_task(
    world: World,
    todo_ref_id: EntityId,
    *,
    at: Timestamp,
    status: InboxTaskStatus = InboxTaskStatus.NOT_STARTED,
    archival_reason: JupiterArchivalReason | None = None,
) -> InboxTask:
    """An inbox task of a todo, stored as made at a time, with no todo behind it."""
    ctx = make_domain_context(at)
    task = InboxTask.new_inbox_task_for_todo(
        ctx,
        inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
        todo_ref_id=todo_ref_id,
        name=InboxTaskName(f"Todo {todo_ref_id}"),
        status=status,
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=None,
    )
    async with world.uow() as uow:
        task = await uow.get_for(InboxTask).create(task)
        if archival_reason is not None:
            task = await uow.get_for(InboxTask).save(
                task.mark_archived(ctx, archival_reason)
            )
    return task


async def store_chore_task(
    world: World,
    chore_ref_id: EntityId,
    *,
    at: Timestamp,
    completed_at: Timestamp | None = None,
    due: str = "2026-07-10",
) -> InboxTask:
    """An inbox task of a chore, stored as made at a time, done at another if given."""
    task = InboxTask.new_inbox_task_for_chore(
        make_domain_context(at),
        inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
        name=InboxTaskName(f"Chore {chore_ref_id}"),
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=ADate.from_str(due),
        chore_ref_id=chore_ref_id,
        recurring_task_timeline="2026",
        recurring_task_gen_right_now=at,
    )
    async with world.uow() as uow:
        task = await uow.get_for(InboxTask).create(task)
        if completed_at is not None:
            task = await uow.get_for(InboxTask).save(
                task.update(
                    make_domain_context(completed_at),
                    name=UpdateAction.do_nothing(),
                    status=UpdateAction.change_to(InboxTaskStatus.DONE),
                    is_key=UpdateAction.do_nothing(),
                    actionable_date=UpdateAction.do_nothing(),
                    due_date=UpdateAction.do_nothing(),
                    eisen=UpdateAction.do_nothing(),
                    difficulty=UpdateAction.do_nothing(),
                )
            )
    return task


async def store_habit_task(
    world: World,
    habit_ref_id: EntityId,
    *,
    at: Timestamp,
    completed_at: Timestamp | None = None,
    due: str = "2026-07-10",
) -> InboxTask:
    """An inbox task of a habit, stored as made at a time, done at another if given."""
    task = InboxTask.new_inbox_task_for_habit(
        make_domain_context(at),
        inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
        name=InboxTaskName(f"Habit {habit_ref_id}"),
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=ADate.from_str(due),
        habit_ref_id=habit_ref_id,
        recurring_task_timeline="2026",
        recurring_task_repeat_index=0,
        recurring_task_gen_right_now=at,
        repeats_in_period_count=None,
    )
    async with world.uow() as uow:
        task = await uow.get_for(InboxTask).create(task)
        if completed_at is not None:
            task = await uow.get_for(InboxTask).save(
                task.update(
                    make_domain_context(completed_at),
                    name=UpdateAction.do_nothing(),
                    status=UpdateAction.change_to(InboxTaskStatus.DONE),
                    is_key=UpdateAction.do_nothing(),
                    actionable_date=UpdateAction.do_nothing(),
                    due_date=UpdateAction.do_nothing(),
                    eisen=UpdateAction.do_nothing(),
                    difficulty=UpdateAction.do_nothing(),
                )
            )
    return task


async def a_todo_task(
    world: World, name: str = "Buy milk", *, as_user: EntityId | None = None
) -> InboxTask:
    """The inbox task of a new todo, made the way the WebUI makes one."""
    result = await world.execute(
        TodoTaskCreateUseCase,
        TodoTaskCreateArgs(
            name=InboxTaskName(name),
            aspect_ref_id=None,
            chapter_ref_id=None,
            goal_ref_id=None,
            time_plan_ref_id=None,
            time_plan_activity_kind=None,
            time_plan_activity_feasability=None,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=None,
            due_date=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
        as_user=as_user,
    )
    return result.new_inbox_task


async def a_big_plan(world: World, *, as_user: EntityId | None = None) -> BigPlan:
    """A new big plan, with no dates."""
    result = await world.execute(
        BigPlanCreateUseCase,
        BigPlanCreateArgs(
            name=BigPlanName("Move house"),
            time_plan_ref_id=None,
            time_plan_activity_kind=None,
            time_plan_activity_feasability=None,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            aspect_ref_id=None,
            chapter_ref_id=None,
            goal_ref_id=None,
            actionable_date=None,
            due_date=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
        as_user=as_user,
    )
    return result.new_big_plan


async def a_big_plan_task(
    world: World, big_plan: BigPlan, *, as_user: EntityId | None = None
) -> InboxTask:
    """A new inbox task of a big plan."""
    result = await world.execute(
        BigPlanCreateInboxTaskUseCase,
        BigPlanCreateInboxTaskArgs(
            big_plan_ref_id=big_plan.ref_id,
            name=InboxTaskName("Pack boxes"),
            time_plan_ref_id=None,
            time_plan_activity_kind=None,
            time_plan_activity_feasability=None,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=None,
            due_date=None,
        ),
        as_user=as_user,
    )
    return result.new_inbox_task


async def a_chore(world: World, *, as_user: EntityId | None = None) -> Chore:
    """A new chore, which inbox tasks can be generated for."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return result.new_chore


async def a_chore_task(world: World, *, as_user: EntityId | None = None) -> InboxTask:
    """The inbox task a new weekly chore gets for the week, as it is made."""
    chore = await a_chore(world, as_user=as_user)
    async with world.uow() as uow:
        (task,) = await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
        )
    return task


async def plan_in_a_week(world: World, task: InboxTask) -> EntityId:
    """Plan a task in a new weekly time plan, and give the plan's id."""
    result = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=ADate.from_str("2026-06-15"), period=RecurringTaskPeriod.WEEKLY
        ),
    )
    time_plan_ref_id = result.new_time_plan.ref_id
    await world.execute(
        TimePlanAssociateInboxTaskWithPlanUseCase,
        TimePlanAssociateInboxTaskWithPlanArgs(
            inbox_task_ref_id=task.ref_id,
            time_plan_ref_ids=[time_plan_ref_id],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    return time_plan_ref_id


async def put_task_in_status(
    world: World, task: InboxTask, status: InboxTaskStatus
) -> InboxTask:
    """Move an inbox task to a status in storage, at the world's time."""
    async with world.uow() as uow:
        stored = await uow.get_for(InboxTask).load_by_id(task.ref_id)
        return await uow.get_for(InboxTask).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(status),
                is_key=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
            )
        )
