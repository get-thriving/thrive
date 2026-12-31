"""Tests for archiving a time plan."""

import pytest
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    a_time_plan,
    activities_of,
    load_time_plan,
    note_of,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.archive import (
    TimePlanArchiveArgs,
    TimePlanArchiveUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_time_plan_is_archived_with_all_it_owns(world: World) -> None:
    """Its note, activities, planning task and tags; what it planned stays."""
    plan = await a_generated_time_plan(world)
    todo = await a_todo(world)
    await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)
    await dress_up(
        world, time_plan_link(plan), contact=False, location=False, note=False
    )

    await world.execute(TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=plan.ref_id))

    archived = await load_time_plan(world, plan)
    assert archived.archived
    assert archived.archival_reason == JupiterArchivalReason.USER.value
    assert (await note_of(world, plan)).archived
    assert all(activity.archived for activity in await activities_of(world, plan))
    async with world.uow() as uow:
        (planning_task,) = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=time_plan_link(plan)
        )
        planned = await uow.get_for(InboxTask).load_by_id(todo.new_inbox_task.ref_id)
    assert planning_task.archived
    left = await what_hangs_off(world, time_plan_link(plan))
    assert left["tag_links"] == [True]
    assert all(all(archived) for archived in left.values()), left
    assert not planned.archived


async def test_a_writer_can_archive_a_shared_time_plan(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.WRITER)
    await invite(world, time_plan_link(plan), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimePlanArchiveUseCase,
            TimePlanArchiveArgs(ref_id=plan.ref_id),
            as_user=carol,
        )
    await world.execute(
        TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=plan.ref_id), as_user=bob
    )

    assert (await load_time_plan(world, plan)).archived
