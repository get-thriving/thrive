"""Tests for loading a time plan activity and what it targets."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.archive import (
    TimePlanActivityArchiveArgs,
    TimePlanActivityArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.use_case.load_target import (
    TimePlanActivityLoadTargetArgs,
    TimePlanActivityLoadTargetResult,
    TimePlanActivityLoadTargetUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    TARGET_KINDS_AND_FEATURES,
    a_time_plan,
    activities_of,
    plan_a_target_of_kind,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError

_DAILY = RecurringTaskPeriod.DAILY


async def _load(
    world: World,
    activity: TimePlanActivity,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> TimePlanActivityLoadTargetResult:
    return await world.execute(
        TimePlanActivityLoadTargetUseCase,
        TimePlanActivityLoadTargetArgs(
            ref_id=activity.ref_id, allow_archived=allow_archived
        ),
        as_user=as_user,
    )


def _targets(result: TimePlanActivityLoadTargetResult) -> list[object]:
    return [
        target
        for target in (
            result.target_inbox_task,
            result.target_big_plan,
            result.target_todo_task,
            result.target_habit,
            result.target_habit_stack,
            result.target_chore,
            result.target_chore_stack,
        )
        if target is not None
    ]


async def test_a_big_plan_and_an_inbox_task_are_loaded(world: World) -> None:
    """Each the only target given."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    [big_plan_activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    [task_activity] = await plan_inbox_tasks(world, plan, task.ref_id)

    for_big_plan = await _load(world, big_plan_activity)
    for_task = await _load(world, task_activity)

    assert for_big_plan.time_plan_activity == big_plan_activity
    assert for_big_plan.target_big_plan is not None
    assert for_big_plan.target_big_plan.ref_id == big_plan.ref_id
    assert len(_targets(for_big_plan)) == 1
    assert for_task.target_inbox_task is not None
    assert for_task.target_inbox_task.ref_id == task.ref_id
    assert len(_targets(for_task)) == 1
    assert for_task.habit_stack_members == []
    assert for_task.chore_stack_members == []


async def test_a_habit_stack_comes_with_its_members(world: World) -> None:
    """All of them."""
    plan = await a_time_plan(world)
    stretch = await a_habit(world, "Stretch", period=_DAILY)
    read = await a_habit(world, "Read", period=_DAILY)
    stack = await a_habit_stack(world, "Morning routine", stretch, read, period=_DAILY)
    await plan_habit_stacks(world, plan.ref_id, stack)
    [activity] = [
        a for a in await activities_of(world, plan) if a.is_target_habit_stack
    ]

    result = await _load(world, activity)

    assert result.target_habit_stack is not None
    assert result.target_habit_stack.ref_id == stack.ref_id
    assert {h.ref_id for h in result.habit_stack_members} == {
        stretch.ref_id,
        read.ref_id,
    }


async def test_a_target_whose_feature_is_off_is_left_out(world: World) -> None:
    """The activity is still loaded."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    result = await _load(world, activity)

    assert result.time_plan_activity.ref_id == activity.ref_id
    assert _targets(result) == []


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


async def test_a_reader_of_the_plan_sees_the_target_and_a_stranger_does_not(
    world: World,
) -> None:
    """The target comes with the activity, shared or not."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    result = await _load(world, activity, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, activity, as_user=carol)

    assert result.target_big_plan is not None
    assert result.target_big_plan.ref_id == big_plan.ref_id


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
    """And left out while it is off; a chore stack comes with its members."""
    activity = await plan_a_target_of_kind(world, await a_time_plan(world), kind)

    result = await _load(world, activity)
    [target] = _targets(result)
    assert target.ref_id == activity.target.ref_id  # type: ignore[attr-defined]
    if kind == "ChoreStack":
        assert len(result.chore_stack_members) == 1

    await world.set_workspace_feature(feature, False)
    assert _targets(await _load(world, activity)) == []
