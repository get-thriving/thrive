"""Tests for putting a todo task in some time plans."""

import pytest
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_todo_task_with_plan import (
    TimePlanAssociateTodoTaskWithPlanArgs,
    TimePlanAssociateTodoTaskWithPlanResult,
    TimePlanAssociateTodoTaskWithPlanUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_WEEKLY = RecurringTaskPeriod.WEEKLY


async def _associate(
    world: World,
    todo_task_ref_id: EntityId,
    *time_plan_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateTodoTaskWithPlanResult:
    return await world.execute(
        TimePlanAssociateTodoTaskWithPlanUseCase,
        TimePlanAssociateTodoTaskWithPlanArgs(
            todo_task_ref_id=todo_task_ref_id,
            time_plan_ref_ids=list(time_plan_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def _due_date(world: World, ref_id: EntityId) -> ADate | None:
    async with world.uow() as uow:
        return (await uow.get_for(InboxTask).load_by_id(ref_id)).due_date


async def test_a_todo_goes_in_each_plan_due_at_the_end_of_the_last(
    world: World,
) -> None:
    """Planned again in a plan it is in already is no change."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, _WEEKLY, "2026-06-22")
    todo = await a_todo(world)

    result = await _associate(
        world, todo.new_todo_task.ref_id, this_week.ref_id, next_week.ref_id
    )
    again = await _associate(world, todo.new_todo_task.ref_id, this_week.ref_id)

    assert {a.time_plan.ref_id for a in result.new_time_plan_activities} == {
        this_week.ref_id,
        next_week.ref_id,
    }
    assert again.new_time_plan_activities == []
    assert await _due_date(world, todo.new_inbox_task.ref_id) == ADate.from_str(
        "2026-06-28"
    )


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No plans, or a plan too long for todos."""
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, todo.new_todo_task.ref_id)
    with pytest.raises(InputValidationError, match="does not allow todo task"):
        await _associate(world, todo.new_todo_task.ref_id, monthly.ref_id)

    assert await activities_of(world, monthly) == []


async def test_a_todo_one_only_reads_is_planned_but_keeps_its_date(
    world: World,
) -> None:
    """Its writers decide when it is due; one never seen is refused."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    shared = await a_todo(world, "Shared")
    written = await a_todo(world, "Written")
    private = await a_todo(world, "Private")
    await invite(world, todo_link(shared.new_todo_task), bob)
    await invite(world, todo_link(written.new_todo_task), bob, level=AccessLevel.WRITER)

    await _associate(world, shared.new_todo_task.ref_id, plan.ref_id, as_user=bob)
    await _associate(world, written.new_todo_task.ref_id, plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, private.new_todo_task.ref_id, plan.ref_id, as_user=bob)

    assert await _due_date(world, shared.new_inbox_task.ref_id) is None
    assert await _due_date(world, written.new_inbox_task.ref_id) == ADate.from_str(
        "2026-06-21"
    )


async def test_a_plan_one_only_reads_takes_nothing(world: World) -> None:
    """Planning is writing to it."""
    bob = await another_user(world)
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob)
    bobs = await a_todo(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, bobs.new_todo_task.ref_id, plan.ref_id, as_user=bob)
