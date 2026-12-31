"""Tests for removing a time plan."""

import pytest
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    a_time_plan,
    activities_of,
    life_plan_links_of,
    plan_inbox_tasks,
    time_plan_link,
    time_plans_of,
)
from jupiter.core.apps.time_plans.use_case.change_time_config import (
    TimePlanChangeTimeConfigArgs,
    TimePlanChangeTimeConfigUseCase,
)
from jupiter.core.apps.time_plans.use_case.remove import (
    TimePlanRemoveArgs,
    TimePlanRemoveUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_a_time_plan_is_removed_with_all_it_owns(world: World) -> None:
    """Its note, activities, planning task, tags, publishing and links."""
    aspect = await an_aspect(world, "Health")
    plan = await a_generated_time_plan(world)
    todo = await a_todo(world)
    await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)
    await dress_up(
        world,
        time_plan_link(plan),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )
    await world.execute(
        TimePlanChangeTimeConfigUseCase,
        TimePlanChangeTimeConfigArgs(
            ref_id=plan.ref_id,
            right_now=UpdateAction.do_nothing(),
            period=UpdateAction.do_nothing(),
            chapter_ref_ids=UpdateAction.do_nothing(),
            aspect_ref_ids=UpdateAction.change_to([aspect.ref_id]),
            goal_ref_ids=UpdateAction.do_nothing(),
        ),
    )

    await world.execute(TimePlanRemoveUseCase, TimePlanRemoveArgs(ref_id=plan.ref_id))

    assert await time_plans_of(world) == []
    assert await activities_of(world, plan) == []
    assert await life_plan_links_of(world, plan) == ([], [], [])
    assert await status_of(world, time_plan_link(plan), world.user_ref_id) is None
    assert all(
        found == []
        for found in (await what_hangs_off(world, time_plan_link(plan))).values()
    )
    async with world.uow() as uow:
        assert (
            await uow.get_for(InboxTask).find_all_generic(
                parent_ref_id=None, allow_archived=True, owner=time_plan_link(plan)
            )
            == []
        )
        planned = await uow.get_for(InboxTask).load_by_id(todo.new_inbox_task.ref_id)
    assert not planned.archived


async def test_a_writer_can_remove_a_shared_time_plan(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.WRITER)
    await invite(world, time_plan_link(plan), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimePlanRemoveUseCase, TimePlanRemoveArgs(ref_id=plan.ref_id), as_user=carol
        )
    await world.execute(
        TimePlanRemoveUseCase, TimePlanRemoveArgs(ref_id=plan.ref_id), as_user=bob
    )

    assert await time_plans_of(world) == []
