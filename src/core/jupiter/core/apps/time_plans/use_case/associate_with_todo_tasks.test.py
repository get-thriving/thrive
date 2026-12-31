"""Tests for putting todo tasks in a time plan."""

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
from jupiter.core.apps.time_plans.use_case.associate_with_todo_tasks import (
    TimePlanAssociateWithTodoTasksArgs,
    TimePlanAssociateWithTodoTasksResult,
    TimePlanAssociateWithTodoTasksUseCase,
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
    time_plan_ref_id: EntityId,
    *todo_task_ref_ids: EntityId,
    override_existing_dates: bool = False,
    as_user: EntityId | None = None,
) -> TimePlanAssociateWithTodoTasksResult:
    return await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=time_plan_ref_id,
            todo_task_ref_ids=list(todo_task_ref_ids),
            override_existing_dates=override_existing_dates,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def _due_date(world: World, ref_id: EntityId) -> ADate | None:
    async with world.uow() as uow:
        return (await uow.get_for(InboxTask).load_by_id(ref_id)).due_date


async def test_a_todo_task_is_planned_and_due_at_the_end_of_the_plan(
    world: World,
) -> None:
    """Once: planning it again is no change."""
    plan = await a_time_plan(world)
    todo = await a_todo(world)

    result = await _associate(world, plan.ref_id, todo.new_todo_task.ref_id)
    again = await _associate(world, plan.ref_id, todo.new_todo_task.ref_id)

    [activity] = result.new_time_plan_activities
    assert activity.is_target_todo_task
    assert activity.target.ref_id == todo.new_todo_task.ref_id
    assert again.new_time_plan_activities == []
    assert await _due_date(world, todo.new_inbox_task.ref_id) == ADate.from_str(
        "2026-06-21"
    )


async def test_a_due_date_is_kept_unless_asked_to_override_it(world: World) -> None:
    """The later plan moves it only when told to."""
    plan = await a_time_plan(world)
    later = await a_time_plan(world, _WEEKLY, "2026-06-22")
    todo = await a_todo(world)
    await _associate(world, plan.ref_id, todo.new_todo_task.ref_id)

    await _associate(world, later.ref_id, todo.new_todo_task.ref_id)
    kept = await _due_date(world, todo.new_inbox_task.ref_id)
    await _associate(
        world, later.ref_id, todo.new_todo_task.ref_id, override_existing_dates=True
    )
    moved = await _due_date(world, todo.new_inbox_task.ref_id)

    assert kept == ADate.from_str("2026-06-21")
    assert moved == ADate.from_str("2026-06-28")


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No todo tasks, or a plan too long for them."""
    plan = await a_time_plan(world)
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="You must specifiy"):
        await _associate(world, plan.ref_id)
    with pytest.raises(InputValidationError, match="daily or weekly"):
        await _associate(world, monthly.ref_id, todo.new_todo_task.ref_id)

    assert await activities_of(world, plan) == []


async def test_a_todo_one_only_reads_is_planned_but_keeps_its_date(
    world: World,
) -> None:
    """Its writers decide when it is due; one never seen is refused."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    shared = await a_todo(world, "Shared")
    private = await a_todo(world, "Private")
    await invite(world, todo_link(shared.new_todo_task), bob)

    await _associate(world, plan.ref_id, shared.new_todo_task.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, plan.ref_id, private.new_todo_task.ref_id, as_user=bob)

    assert await _due_date(world, shared.new_inbox_task.ref_id) is None
    assert len(await activities_of(world, plan)) == 1


async def test_a_todo_one_writes_gets_its_date(world: World) -> None:
    """When shared to be written."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    shared = await a_todo(world, "Shared")
    await invite(world, todo_link(shared.new_todo_task), bob, level=AccessLevel.WRITER)

    await _associate(world, plan.ref_id, shared.new_todo_task.ref_id, as_user=bob)

    assert await _due_date(world, shared.new_inbox_task.ref_id) == ADate.from_str(
        "2026-06-21"
    )


async def test_only_a_writer_of_the_plan_puts_todos_in_it(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob)
    bobs = await a_todo(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, plan.ref_id, bobs.new_todo_task.ref_id, as_user=bob)
