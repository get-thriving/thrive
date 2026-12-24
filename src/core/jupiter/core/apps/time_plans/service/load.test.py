"""Tests for the service that loads a time plan and what hangs off it."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import put_in_status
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
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.service.load import (
    TimePlanLoadResult,
    TimePlanLoadService,
)
from jupiter.core.apps.time_plans.sub.activity.doneness import TimePlanActivityDoneness
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_todo_tasks import (
    TimePlanAssociateWithTodoTasksArgs,
    TimePlanAssociateWithTodoTasksUseCase,
)
from jupiter.core.apps.time_plans.use_case.change_time_config import (
    TimePlanChangeTimeConfigArgs,
    TimePlanChangeTimeConfigUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo, plan_todos, todo_link
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    put_task_in_status,
)
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.features import WorkspaceFeature
from jupiter.core.test_helper.use_case.workspace_set_feature import (
    WorkspaceSetFeatureArgs,
    WorkspaceSetFeatureUseCase,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.update_action import UpdateAction

_WEEKLY = RecurringTaskPeriod.WEEKLY


async def _load(
    world: World,
    time_plan: TimePlan,
    *,
    as_user: EntityId | None = None,
    user_ref_id: EntityId | None = None,
    allow_archived: bool = False,
    include_targets: bool = False,
    include_completed_nontarget: bool = False,
    include_other_time_plans: bool = False,
    include_publish_entity: bool = True,
) -> TimePlanLoadResult:
    async with world.uow() as uow:
        return await TimePlanLoadService().do_it(
            uow,
            time_plan,
            crown_entity_reader=AclCrownEntityReader(uow, as_user or world.user_ref_id),
            user_ref_id=user_ref_id,
            allow_archived=allow_archived,
            include_targets=include_targets,
            include_completed_nontarget=include_completed_nontarget,
            include_other_time_plans=include_other_time_plans,
            include_publish_entity=include_publish_entity,
        )


async def test_a_bare_time_plan_loads_with_its_note(world: World) -> None:
    """What is not asked for is left out, and nothing else hangs off it."""
    plan = await a_time_plan(world)

    result = await _load(world, plan)

    assert result.time_plan == plan
    assert result.note.owner == time_plan_link(plan)
    assert result.tags == []
    assert result.activities == []
    assert result.activity_time_event_blocks == []
    assert (result.chapters, result.aspects, result.goals) == ([], [], [])
    assert result.target_inbox_tasks is None
    assert result.target_big_plans is None
    assert result.big_plan_stats is None
    assert result.activity_doneness is None
    assert result.completed_nontarget_inbox_tasks is None
    assert result.completed_nontarget_big_plans is None
    assert result.sub_period_time_plans is None
    assert result.higher_time_plan is None
    assert result.previous_time_plan is None
    assert result.publish_entity is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_its_tags_life_plan_links_publish_and_access_come_along(
    world: World,
) -> None:
    """Unless the publish entity is not wanted."""
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    plan = await a_time_plan(world)
    await _link_chapter(world, plan, chapter.ref_id)
    await dress_up(
        world, time_plan_link(plan), contact=False, location=False, note=False
    )
    published = await publish_entity(world, time_plan_link(plan))

    result = await _load(world, plan, user_ref_id=world.user_ref_id)
    without_publish = await _load(world, plan, include_publish_entity=False)

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [c.ref_id for c in result.chapters] == [chapter.ref_id]
    assert result.publish_entity == published
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert without_publish.publish_entity is None


async def _link_chapter(
    world: World,
    plan: TimePlan,
    chapter_ref_id: EntityId,
    *,
    aspect_ref_ids: list[EntityId] | None = None,
    goal_ref_ids: list[EntityId] | None = None,
) -> None:
    await world.execute(
        TimePlanChangeTimeConfigUseCase,
        TimePlanChangeTimeConfigArgs(
            ref_id=plan.ref_id,
            right_now=UpdateAction.do_nothing(),
            period=UpdateAction.do_nothing(),
            chapter_ref_ids=UpdateAction.change_to([chapter_ref_id]),
            aspect_ref_ids=(
                UpdateAction.change_to(aspect_ref_ids)
                if aspect_ref_ids is not None
                else UpdateAction.do_nothing()
            ),
            goal_ref_ids=(
                UpdateAction.change_to(goal_ref_ids)
                if goal_ref_ids is not None
                else UpdateAction.do_nothing()
            ),
        ),
    )


async def test_the_aspects_and_goals_it_is_for_come_along(world: World) -> None:
    """Each once."""
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    plan = await a_time_plan(world)
    await _link_chapter(
        world,
        plan,
        chapter.ref_id,
        aspect_ref_ids=[aspect.ref_id],
        goal_ref_ids=[goal.ref_id],
    )

    result = await _load(world, plan)

    assert [a.ref_id for a in result.aspects] == [aspect.ref_id]
    assert [g.ref_id for g in result.goals] == [goal.ref_id]


async def test_the_life_plan_links_need_the_life_plan(world: World) -> None:
    """With the feature off, no chapters, aspects or goals are shown."""
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    plan = await a_time_plan(world)
    await _link_chapter(world, plan, chapter.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    result = await _load(world, plan)

    assert result.chapters == []


async def test_a_plan_without_a_note_cannot_be_loaded(world: World) -> None:
    """Every time plan has one."""
    plan = await a_time_plan(world)
    async with world.uow() as uow:
        (note,) = await uow.get_for(Note).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=time_plan_link(plan)
        )
        await uow.get_for(Note).remove(world.domain_context(), note.ref_id)

    with pytest.raises(EntityNotFoundError, match="Could not find note"):
        await _load(world, plan)


async def test_the_targets_of_the_activities_come_along(world: World) -> None:
    """Every kind of target, and how far along each activity is."""
    plan = await a_time_plan(world)
    loose = await a_todo(world, "Buy milk")
    via_todo = await a_todo(world, "Call the bank")
    big_plan = await a_big_plan(world)
    habit = await a_habit(world)
    habit_stack = await a_habit_stack(world, "Morning routine")
    chore = await a_chore(world)
    chore_stack = await a_chore_stack(world, "Saturday cleaning")
    await plan_inbox_tasks(world, plan, loose.new_inbox_task.ref_id)
    await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=plan.ref_id,
            todo_task_ref_ids=[via_todo.new_todo_task.ref_id],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    await plan_big_plans(world, plan, big_plan.ref_id)
    await plan_habits(world, plan.ref_id, habit)
    await plan_habit_stacks(world, plan.ref_id, habit_stack)
    await plan_chores(world, plan.ref_id, chore)
    await plan_chore_stacks(world, plan.ref_id, chore_stack)
    await put_task_in_status(world, loose.new_inbox_task, InboxTaskStatus.DONE)

    result = await _load(world, plan, include_targets=True)

    # Planning a habit or a chore plans its task for the week as well.
    assert {it.owner.the_type for it in result.target_inbox_tasks or []} == {
        "TodoTask",
        "Habit",
        "Chore",
    }
    assert {
        loose.new_inbox_task.ref_id,
        via_todo.new_inbox_task.ref_id,
    } <= {it.ref_id for it in result.target_inbox_tasks or []}
    assert [t.ref_id for t in result.target_todo_tasks or []] == [
        via_todo.new_todo_task.ref_id
    ]
    assert [bp.ref_id for bp in result.target_big_plans or []] == [big_plan.ref_id]
    assert [s.big_plan.ref_id for s in result.big_plan_stats or []] == [big_plan.ref_id]
    assert [h.ref_id for h in result.target_habits or []] == [habit.ref_id]
    assert [s.ref_id for s in result.target_habit_stacks or []] == [habit_stack.ref_id]
    assert [c.ref_id for c in result.target_chores or []] == [chore.ref_id]
    assert [s.ref_id for s in result.target_chore_stacks or []] == [chore_stack.ref_id]
    doneness = result.activity_doneness or {}
    assert set(doneness) == {a.ref_id for a in result.activities}
    (loose_activity,) = [
        a
        for a in result.activities
        if a.is_target_inbox_task and a.target.ref_id == loose.new_inbox_task.ref_id
    ]
    assert doneness[loose_activity.ref_id] == TimePlanActivityDoneness.DONE


async def test_targets_of_features_that_are_off_are_left_out(world: World) -> None:
    """They are not there to show."""
    plan = await a_time_plan(world)
    for feature in (
        WorkspaceFeature.TODO_TASK,
        WorkspaceFeature.HABITS,
        WorkspaceFeature.CHORES,
        WorkspaceFeature.BIG_PLANS,
    ):
        await world.set_workspace_feature(feature, False)

    result = await _load(world, plan, include_targets=True)

    assert result.target_inbox_tasks == []
    assert result.target_todo_tasks is None
    assert result.target_habits is None
    assert result.target_habit_stacks is None
    assert result.target_chores is None
    assert result.target_chore_stacks is None
    assert result.target_big_plans is None
    assert result.big_plan_stats is None
    assert result.activity_doneness == {}


async def test_the_plans_around_it_come_along(world: World) -> None:
    """The smaller plans in it, the bigger one it is in, and the one before."""
    month = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    this_week = await a_time_plan(world, _WEEKLY, "2026-06-15")
    last_week = await a_time_plan(world, _WEEKLY, "2026-06-08")

    of_month = await _load(world, month, include_other_time_plans=True)
    of_week = await _load(world, this_week, include_other_time_plans=True)

    assert {p.ref_id for p in of_month.sub_period_time_plans or []} == {
        this_week.ref_id,
        last_week.ref_id,
    }
    assert of_month.higher_time_plan is None
    assert of_week.sub_period_time_plans == []
    assert of_week.higher_time_plan is not None
    assert of_week.higher_time_plan.ref_id == month.ref_id
    assert of_week.previous_time_plan is not None
    assert of_week.previous_time_plan.ref_id == last_week.ref_id


async def test_what_was_done_in_the_period_outside_the_plan_comes_along(
    world: World,
) -> None:
    """Inbox tasks finished in the period that are not activities of the plan."""
    plan = await a_time_plan(world)
    in_plan = await a_todo(world, "In the plan")
    outside = await a_todo(world, "Outside the plan")
    not_done = await a_todo(world, "Not done")
    await plan_inbox_tasks(world, plan, in_plan.new_inbox_task.ref_id)
    await put_task_in_status(world, in_plan.new_inbox_task, InboxTaskStatus.DONE)
    await put_task_in_status(world, outside.new_inbox_task, InboxTaskStatus.DONE)

    result = await _load(
        world, plan, include_targets=True, include_completed_nontarget=True
    )

    assert [it.ref_id for it in result.completed_nontarget_inbox_tasks or []] == [
        outside.new_inbox_task.ref_id
    ]
    assert result.completed_nontarget_big_plans == []
    assert not_done.new_inbox_task.ref_id not in {
        it.ref_id for it in result.completed_nontarget_inbox_tasks or []
    }


async def test_a_shared_plan_is_shown_as_it_is_in_its_owners_workspace(
    world: World,
) -> None:
    """Their features and tasks, and of those only what the reader may see."""
    bob = await another_user(world)
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    plan = await a_time_plan(world)
    await _link_chapter(world, plan, chapter.ref_id)
    await invite(world, time_plan_link(plan), bob)
    private = await a_todo(world, "Private")
    shared = await a_todo(world, "Shared")
    await invite(world, todo_link(shared.new_todo_task), bob)
    bobs_own = await a_todo(world, "Bob's own", as_user=bob)
    for task in (private, shared):
        await put_task_in_status(world, task.new_inbox_task, InboxTaskStatus.DONE)
    await put_task_in_status(world, bobs_own.new_inbox_task, InboxTaskStatus.DONE)
    await world.execute(
        WorkspaceSetFeatureUseCase,
        WorkspaceSetFeatureArgs(WorkspaceFeature.LIFE_PLAN, False),
        as_user=bob,
    )

    result = await _load(
        world,
        plan,
        as_user=bob,
        user_ref_id=bob,
        include_targets=True,
        include_completed_nontarget=True,
    )

    assert [c.ref_id for c in result.chapters] == [chapter.ref_id]
    completed: list[InboxTask] = result.completed_nontarget_inbox_tasks or []
    assert [it.ref_id for it in completed] == [shared.new_inbox_task.ref_id]
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER


async def test_a_todo_planned_with_its_task_has_the_task_once(world: World) -> None:
    """The task is a target of its own, and of the todo."""
    plan = await a_time_plan(world)
    todo = await a_todo(world, "Call the bank")
    await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)
    await plan_todos(world, plan.ref_id, todo.new_todo_task)

    result = await _load(world, plan, include_targets=True)

    assert [it.ref_id for it in result.target_inbox_tasks or []] == [
        todo.new_inbox_task.ref_id
    ]


async def test_a_big_plan_done_in_the_period_outside_the_plan_comes_along(
    world: World,
) -> None:
    """With its stats, next to those of the plan's own."""
    plan = await a_time_plan(world)
    in_plan = await a_big_plan(world)
    outside = await put_in_status(world, await a_big_plan(world), BigPlanStatus.DONE)
    await plan_big_plans(world, plan, in_plan.ref_id)

    result = await _load(
        world, plan, include_targets=True, include_completed_nontarget=True
    )

    assert [bp.ref_id for bp in result.completed_nontarget_big_plans or []] == [
        outside.ref_id
    ]
    assert {s.big_plan.ref_id for s in result.big_plan_stats or []} == {
        in_plan.ref_id,
        outside.ref_id,
    }
