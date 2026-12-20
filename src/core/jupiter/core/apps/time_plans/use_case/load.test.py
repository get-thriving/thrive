"""Tests for loading a time plan."""

import pytest
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.archive import (
    TimePlanArchiveArgs,
    TimePlanArchiveUseCase,
)
from jupiter.core.apps.time_plans.use_case.load import (
    TimePlanLoadArgs,
    TimePlanLoadUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


def _args(
    ref_id: EntityId, allow_archived: bool = False, *, include: bool = False
) -> TimePlanLoadArgs:
    return TimePlanLoadArgs(
        ref_id=ref_id,
        allow_archived=allow_archived,
        include_targets=include,
        include_completed_nontarget=include,
        include_other_time_plans=include,
    )


async def test_a_time_plan_is_loaded_with_what_is_asked_for(world: World) -> None:
    """Its targets, the plans around it, and the access of the one asking."""
    weekly = await a_time_plan(world)
    daily = await a_time_plan(world, RecurringTaskPeriod.DAILY)
    todo = await a_todo(world)
    await plan_inbox_tasks(world, weekly, todo.new_inbox_task.ref_id)

    bare = await world.execute(TimePlanLoadUseCase, _args(weekly.ref_id))
    full = await world.execute(TimePlanLoadUseCase, _args(weekly.ref_id, include=True))

    assert bare.time_plan.ref_id == weekly.ref_id
    assert bare.target_inbox_tasks is None
    assert bare.sub_period_time_plans is None
    assert bare.access_status is not None
    assert bare.access_status.user_ref_id == world.user_ref_id
    assert [it.ref_id for it in full.target_inbox_tasks or []] == [
        todo.new_inbox_task.ref_id
    ]
    assert [it.ref_id for it in full.sub_period_time_plans or []] == [daily.ref_id]
    assert full.completed_nontarget_inbox_tasks == []


async def test_an_archived_time_plan_is_loaded_only_when_asked(world: World) -> None:
    """With its archived note."""
    plan = await a_time_plan(world)
    await world.execute(TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=plan.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(TimePlanLoadUseCase, _args(plan.ref_id))
    result = await world.execute(
        TimePlanLoadUseCase, _args(plan.ref_id, allow_archived=True)
    )

    assert result.time_plan.archived
    assert result.note.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    result = await world.execute(
        TimePlanLoadUseCase, _args(plan.ref_id, include=True), as_user=bob
    )

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(TimePlanLoadUseCase, _args(plan.ref_id), as_user=carol)


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    plan = await a_time_plan(world)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(TimePlanLoadUseCase, _args(plan.ref_id))
