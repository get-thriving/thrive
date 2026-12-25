"""Tests for loading a time plan activity with all about its target."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
)
from jupiter.core.apps.habits.testing.builders import a_habit, plan_habits
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.archive import (
    TimePlanActivityArchiveArgs,
    TimePlanActivityArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.use_case.load import (
    TimePlanActivityLoadArgs,
    TimePlanActivityLoadResult,
    TimePlanActivityLoadUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    TARGET_KINDS_AND_FEATURES,
    a_time_plan,
    activities_of,
    activity_link,
    plan_a_target_of_kind,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_todo_tasks import (
    TimePlanAssociateWithTodoTasksArgs,
    TimePlanAssociateWithTodoTasksUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.common.sub.notes.testing.builders import create_note
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_time_plan_activity import (
    TimeEventInDayBlockCreateForTimePlanActivityArgs,
    TimeEventInDayBlockCreateForTimePlanActivityUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _load(
    world: World,
    activity: TimePlanActivity,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> TimePlanActivityLoadResult:
    return await world.execute(
        TimePlanActivityLoadUseCase,
        TimePlanActivityLoadArgs(ref_id=activity.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_big_plan_comes_with_its_info_the_note_and_the_blocks(
    world: World,
) -> None:
    """Of the activity, not of the big plan."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    note = await create_note(world, activity_link(activity))
    await world.execute(
        TimeEventInDayBlockCreateForTimePlanActivityUseCase,
        TimeEventInDayBlockCreateForTimePlanActivityArgs(
            time_plan_activity_ref_id=activity.ref_id,
            start_date=world.time.get_current_date(),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
    )

    result = await _load(world, activity)

    assert result.time_plan_activity.ref_id == activity.ref_id
    assert result.target_big_plan is not None
    assert result.target_big_plan.ref_id == big_plan.ref_id
    assert result.target_big_plan_info is not None
    assert result.target_big_plan_info.big_plan.ref_id == big_plan.ref_id
    assert result.target_inbox_task is None
    assert result.note is not None
    assert result.note.ref_id == note.ref_id
    assert [b.duration_mins for b in result.time_event_blocks] == [60]


async def test_each_kind_of_target_comes_with_its_info(world: World) -> None:
    """An inbox task, a todo, a habit and a chore stack."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    todo = await a_todo(world, "Buy milk")
    read = await a_habit(world, "Read")
    dust = await a_chore(world, "Dust")
    stack = await a_chore_stack(world, "Saturday cleaning", dust)
    [task_activity] = [
        a
        for a in await plan_inbox_tasks(world, plan, task.ref_id)
        if a.is_target_inbox_task
    ]
    todo_result = await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=plan.ref_id,
            todo_task_ref_ids=[todo.new_todo_task.ref_id],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    await plan_habits(world, plan.ref_id, read)
    await plan_chore_stacks(world, plan.ref_id, stack)
    activities = await activities_of(world, plan)
    [habit_activity] = [a for a in activities if a.is_target_habit]
    [stack_activity] = [a for a in activities if a.is_target_chore_stack]

    for_task = await _load(world, task_activity)
    for_todo = await _load(world, todo_result.new_time_plan_activities[0])
    for_habit = await _load(world, habit_activity)
    for_stack = await _load(world, stack_activity)

    assert for_task.target_inbox_task_info is not None
    assert for_task.target_inbox_task_info.big_plan is not None
    assert for_task.target_inbox_task_info.big_plan.ref_id == big_plan.ref_id
    assert for_todo.target_todo_task_info is not None
    assert (
        for_todo.target_todo_task_info.inbox_task.ref_id == todo.new_inbox_task.ref_id
    )
    assert for_habit.target_habit_info is not None
    assert for_habit.target_habit_info.habit.ref_id == read.ref_id
    assert for_stack.target_chore_stack_info is not None
    assert [c.ref_id for c in for_stack.target_chore_stack_info.chores] == [dust.ref_id]
    assert for_stack.note is None


async def test_a_target_whose_feature_is_off_is_left_out(world: World) -> None:
    """The activity is still loaded."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    result = await _load(world, activity)

    assert result.time_plan_activity.ref_id == activity.ref_id
    assert result.target_big_plan is None
    assert result.target_big_plan_info is None


async def test_an_archived_activity_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.execute(
        TimePlanActivityArchiveUseCase,
        TimePlanActivityArchiveArgs(ref_id=activity.ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, activity)
    result = await _load(world, activity, allow_archived=True)

    assert result.time_plan_activity.archived


async def test_a_reader_of_the_plan_loads_it_and_a_stranger_does_not(
    world: World,
) -> None:
    """With its target."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    result = await _load(world, activity, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, activity, as_user=carol)

    assert result.target_big_plan_info is not None
    assert result.target_big_plan_info.big_plan.ref_id == big_plan.ref_id


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, activity)


@pytest.mark.parametrize(("kind", "feature"), TARGET_KINDS_AND_FEATURES)
async def test_each_kind_of_target_is_loaded_while_its_feature_is_on(
    world: World, kind: str, feature: WorkspaceFeature
) -> None:
    """With its info; while the feature is off, neither."""
    activity = await plan_a_target_of_kind(world, await a_time_plan(world), kind)

    def _targets(result: TimePlanActivityLoadResult) -> list[object]:
        return [
            target
            for target in (
                result.target_todo_task,
                result.target_todo_task_info,
                result.target_habit,
                result.target_habit_info,
                result.target_habit_stack,
                result.target_habit_stack_info,
                result.target_chore,
                result.target_chore_info,
                result.target_chore_stack,
                result.target_chore_stack_info,
            )
            if target is not None
        ]

    assert len(_targets(await _load(world, activity))) == 2

    await world.set_workspace_feature(feature, False)
    assert _targets(await _load(world, activity)) == []
