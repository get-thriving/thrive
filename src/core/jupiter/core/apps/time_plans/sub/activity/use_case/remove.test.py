"""Tests for removing a time plan activity."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.archive import (
    TimePlanActivityArchiveArgs,
    TimePlanActivityArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.use_case.remove import (
    TimePlanActivityRemoveArgs,
    TimePlanActivityRemoveResult,
    TimePlanActivityRemoveUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _remove(
    world: World, activity: TimePlanActivity, *, as_user: EntityId | None = None
) -> TimePlanActivityRemoveResult:
    return await world.execute(
        TimePlanActivityRemoveUseCase,
        TimePlanActivityRemoveArgs(ref_id=activity.ref_id),
        as_user=as_user,
    )


async def test_a_big_plan_goes_with_its_tasks_in_that_plan_only(world: World) -> None:
    """Archived ones too; the same task in another plan stays."""
    plan = await a_time_plan(world)
    other_plan = await a_time_plan(world, right_now="2026-06-22")
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    other_task = await a_big_plan_task(world, big_plan)
    [big_plan_activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    [task_activity] = await plan_inbox_tasks(world, plan, task.ref_id)
    [archived_activity] = await plan_inbox_tasks(world, plan, other_task.ref_id)
    await world.execute(
        TimePlanActivityArchiveUseCase,
        TimePlanActivityArchiveArgs(ref_id=archived_activity.ref_id),
    )
    other_activities = await plan_inbox_tasks(world, other_plan, task.ref_id)

    result = await _remove(world, big_plan_activity)

    assert set(result.removed_time_plan_activity_ref_ids) == {
        big_plan_activity.ref_id,
        task_activity.ref_id,
        archived_activity.ref_id,
    }
    assert await activities_of(world, plan) == []
    assert {a.ref_id for a in await activities_of(world, other_plan)} == {
        a.ref_id for a in other_activities
    }


async def test_a_chore_stack_goes_with_its_chores_and_their_tasks(
    world: World,
) -> None:
    """Everything planning the stack brought in."""
    plan = await a_time_plan(world)
    dust = await a_chore(world, "Dust")
    mop = await a_chore(world, "Mop")
    stack = await a_chore_stack(world, "Saturday cleaning", dust, mop)
    await plan_chore_stacks(world, plan.ref_id, stack)
    activities = await activities_of(world, plan)
    [stack_activity] = [a for a in activities if a.is_target_chore_stack]

    result = await _remove(world, stack_activity)

    assert len(activities) == 1 + 2 + 2
    assert set(result.removed_time_plan_activity_ref_ids) == {
        a.ref_id for a in activities
    }
    assert await activities_of(world, plan) == []


async def test_a_lone_inbox_task_goes_alone(world: World) -> None:
    """Its big plan stays."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    [big_plan_activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    [task_activity] = await plan_inbox_tasks(world, plan, task.ref_id)

    result = await _remove(world, task_activity)

    assert result.removed_time_plan_activity_ref_ids == [task_activity.ref_id]
    assert [a.ref_id for a in await activities_of(world, plan)] == [
        big_plan_activity.ref_id
    ]


async def test_only_a_writer_of_the_plan_removes_its_activities(
    world: World,
) -> None:
    """A reader is refused."""
    bob = await another_user(world, "Bob")
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, activity, as_user=bob)

    assert len(await activities_of(world, plan)) == 1


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _remove(world, activity)
