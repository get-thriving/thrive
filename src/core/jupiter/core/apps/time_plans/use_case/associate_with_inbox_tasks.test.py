"""Tests for putting inbox tasks in a time plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import big_plan_link
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import (
    TimePlanAlreadyAssociatedWithTargetError,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError

_SUNDAY = ADate.from_str("2026-06-21")


async def _task(world: World, ref_id: EntityId) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(ref_id)


async def test_inbox_tasks_become_activities_due_at_the_end_of_the_plan(
    world: World,
) -> None:
    """As the kind and feasability asked for."""
    plan = await a_time_plan(world)
    todo = await a_todo(world)

    [activity] = await plan_inbox_tasks(
        world,
        plan,
        todo.new_inbox_task.ref_id,
        kind=TimePlanActivityKind.MAKE_PROGRESS,
        feasability=TimePlanActivityFeasability.NICE_TO_HAVE,
    )

    assert activity.target.ref_id == todo.new_inbox_task.ref_id
    assert activity.is_target_inbox_task
    assert activity.kind == TimePlanActivityKind.MAKE_PROGRESS
    assert activity.feasability == TimePlanActivityFeasability.NICE_TO_HAVE
    assert (await _task(world, todo.new_inbox_task.ref_id)).due_date == _SUNDAY


async def test_a_due_date_is_kept_unless_asked_to_override_it(world: World) -> None:
    """And a generated task keeps its own whatever is asked."""
    plan = await a_time_plan(world)
    later = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    todo = await a_todo(world)
    chore_task = await a_chore_task(world)
    await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)

    await plan_inbox_tasks(world, later, todo.new_inbox_task.ref_id)
    assert (await _task(world, todo.new_inbox_task.ref_id)).due_date == _SUNDAY
    await plan_inbox_tasks(
        world,
        later,
        chore_task.ref_id,
        override_existing_dates=True,
    )
    assert (await _task(world, chore_task.ref_id)).due_date == chore_task.due_date

    other = await a_todo(world, "Other")
    await plan_inbox_tasks(world, plan, other.new_inbox_task.ref_id)
    await plan_inbox_tasks(
        world, later, other.new_inbox_task.ref_id, override_existing_dates=True
    )
    assert (await _task(world, other.new_inbox_task.ref_id)).due_date == (
        ADate.from_str("2026-06-28")
    )


async def test_a_task_of_a_big_plan_brings_its_big_plan_along(world: World) -> None:
    """Once, as nice to have progress, with the plan's dates if it had none."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world)
    first = await a_big_plan_task(world, big_plan)
    second = await a_big_plan_task(world, big_plan)

    activities = await plan_inbox_tasks(world, plan, first.ref_id, second.ref_id)

    [big_plan_activity] = [a for a in activities if a.is_target_big_plan]
    assert big_plan_activity.target.ref_id == big_plan.ref_id
    assert big_plan_activity.kind == TimePlanActivityKind.MAKE_PROGRESS
    assert big_plan_activity.feasability == TimePlanActivityFeasability.NICE_TO_HAVE
    assert len(activities) == 3
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored.actionable_date == ADate.from_str("2026-06-15")
    assert stored.due_date == _SUNDAY

    third = await a_big_plan_task(world, big_plan)
    assert len(await plan_inbox_tasks(world, plan, third.ref_id)) == 1


async def test_a_task_is_planned_once(world: World) -> None:
    """Again is refused."""
    plan = await a_time_plan(world)
    todo = await a_todo(world)
    await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)

    with pytest.raises(TimePlanAlreadyAssociatedWithTargetError):
        await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No tasks, a plan too long for them, or a task that is not there."""
    plan = await a_time_plan(world)
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="You must specifiy"):
        await plan_inbox_tasks(world, plan)
    with pytest.raises(InputValidationError, match="does not allow inbox task"):
        await plan_inbox_tasks(world, monthly, todo.new_inbox_task.ref_id)
    with pytest.raises(EntityNotFoundError):
        await plan_inbox_tasks(world, plan, EntityId("999"))

    assert await activities_of(world, plan) == []


async def test_a_task_one_only_reads_is_planned_but_keeps_its_date(
    world: World,
) -> None:
    """One never seen is refused."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    shared = await a_todo(world, "Shared")
    private = await a_todo(world, "Private")
    await invite(world, todo_link(shared.new_todo_task), bob)

    await plan_inbox_tasks(world, plan, shared.new_inbox_task.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await plan_inbox_tasks(world, plan, private.new_inbox_task.ref_id, as_user=bob)

    assert (await _task(world, shared.new_inbox_task.ref_id)).due_date is None


async def test_a_big_plan_one_only_reads_keeps_no_dates(world: World) -> None:
    """Its task and it go in the plan, neither of them dated."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await invite(world, big_plan_link(big_plan), bob)

    await plan_inbox_tasks(world, plan, task.ref_id, as_user=bob)

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert (stored.actionable_date, stored.due_date) == (None, None)
    assert (await _task(world, task.ref_id)).due_date is None
    assert len(await activities_of(world, plan)) == 2


async def test_only_a_writer_of_the_plan_puts_tasks_in_it(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.WRITER)
    await invite(world, time_plan_link(plan), carol)
    bobs = await a_todo(world, "Bob's", as_user=bob)
    carols = await a_todo(world, "Carol's", as_user=carol)

    await plan_inbox_tasks(world, plan, bobs.new_inbox_task.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await plan_inbox_tasks(world, plan, carols.new_inbox_task.ref_id, as_user=carol)

    assert [a.target.ref_id for a in await activities_of(world, plan)] == [
        bobs.new_inbox_task.ref_id
    ]
