"""Tests for putting an inbox task in some time plans."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan as dated_big_plan
from jupiter.core.apps.big_plans.testing.builders import big_plan_link
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_inbox_task_with_plan import (
    TimePlanAssociateInboxTaskWithPlanArgs,
    TimePlanAssociateInboxTaskWithPlanResult,
    TimePlanAssociateInboxTaskWithPlanUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_WEEKLY = RecurringTaskPeriod.WEEKLY


async def _associate(
    world: World,
    inbox_task_ref_id: EntityId,
    *time_plan_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateInboxTaskWithPlanResult:
    return await world.execute(
        TimePlanAssociateInboxTaskWithPlanUseCase,
        TimePlanAssociateInboxTaskWithPlanArgs(
            inbox_task_ref_id=inbox_task_ref_id,
            time_plan_ref_ids=list(time_plan_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def _task(world: World, ref_id: EntityId) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(ref_id)


async def test_a_task_goes_in_each_plan_due_at_the_end_of_the_last(
    world: World,
) -> None:
    """Planned again in a plan it is in already is no change."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, _WEEKLY, "2026-06-22")
    todo = await a_todo(world)

    result = await _associate(
        world, todo.new_inbox_task.ref_id, this_week.ref_id, next_week.ref_id
    )
    again = await _associate(world, todo.new_inbox_task.ref_id, this_week.ref_id)

    assert {a.time_plan.ref_id for a in result.new_time_plan_activities} == {
        this_week.ref_id,
        next_week.ref_id,
    }
    assert again.new_time_plan_activities == []
    assert (await _task(world, todo.new_inbox_task.ref_id)).due_date == (
        ADate.from_str("2026-06-28")
    )


async def test_a_task_of_a_big_plan_brings_its_big_plan_along(world: World) -> None:
    """With the dates of the plans when it had none."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)

    result = await _associate(world, task.ref_id, plan.ref_id)

    assert sorted(a.target.the_type for a in result.new_time_plan_activities) == [
        "BigPlan",
        "InboxTask",
    ]
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored.actionable_date == ADate.from_str("2026-06-15")
    assert stored.due_date == ADate.from_str("2026-06-21")


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No plans, or a plan too long for tasks."""
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, todo.new_inbox_task.ref_id)
    with pytest.raises(InputValidationError, match="does not allow inbox task"):
        await _associate(world, todo.new_inbox_task.ref_id, monthly.ref_id)

    assert await activities_of(world, monthly) == []


async def test_a_task_one_only_reads_keeps_its_date(world: World) -> None:
    """One never seen is refused, as is a plan one only reads."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    adas_plan = await a_time_plan(world)
    await invite(world, time_plan_link(adas_plan), bob)
    shared = await a_todo(world, "Shared")
    private = await a_todo(world, "Private")
    await invite(world, todo_link(shared.new_todo_task), bob)

    await _associate(world, shared.new_inbox_task.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(
            world, private.new_inbox_task.ref_id, bobs_plan.ref_id, as_user=bob
        )
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(
            world, shared.new_inbox_task.ref_id, adas_plan.ref_id, as_user=bob
        )

    assert (await _task(world, shared.new_inbox_task.ref_id)).due_date is None
    assert len(await activities_of(world, bobs_plan)) == 1


async def test_a_big_plan_with_dates_keeps_them(world: World) -> None:
    """Only one without dates takes the plan's."""
    plan = await a_time_plan(world)
    big_plan = await dated_big_plan(
        world,
        actionable_date=ADate.from_str("2026-06-01"),
        due_date=ADate.from_str("2026-07-31"),
    )
    task = await a_big_plan_task(world, big_plan)

    await _associate(world, task.ref_id, plan.ref_id)
    again = await _associate(world, task.ref_id, plan.ref_id)

    assert again.new_time_plan_activities == []
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored.actionable_date == ADate.from_str("2026-06-01")
    assert stored.due_date == ADate.from_str("2026-07-31")


async def test_a_big_plan_one_only_reads_keeps_no_dates(world: World) -> None:
    """Its task goes in the plan, with it, but neither is dated."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await invite(world, big_plan_link(big_plan), bob)

    result = await _associate(world, task.ref_id, bobs_plan.ref_id, as_user=bob)

    assert len(result.new_time_plan_activities) == 2
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored.actionable_date is None
    assert (await _task(world, task.ref_id)).due_date is None
