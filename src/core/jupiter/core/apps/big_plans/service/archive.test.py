"""Tests for archiving a big plan."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.archive import BigPlanArchiveService
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
    what_else_hangs_off,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.common.sub.inbox_tasks.use_case.archive import (
    InboxTaskArchiveArgs,
    InboxTaskArchiveUseCase,
)
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(
    world: World,
    big_plan: BigPlan,
    reason: JupiterArchivalReason = JupiterArchivalReason.USER,
) -> list[str]:
    async with world.uow() as uow:
        big_plan = await uow.get_for(BigPlan).load_by_id(
            big_plan.ref_id, allow_archived=True
        )
        result = await BigPlanArchiveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), big_plan, reason
        )
    return [str(it.name) for it in result.archived_inbox_tasks]


async def test_a_big_plan_is_archived_with_all_it_owns(world: World) -> None:
    """Its inbox tasks, milestones, time blocks, note, links and publishing."""
    big_plan, _ = await a_dressed_up_big_plan(world)
    await a_big_plan_task(world, big_plan)

    archived_tasks = await _archive(world, big_plan)

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(
            big_plan.ref_id, allow_archived=True
        )
    assert stored.archived
    assert (
        stored.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
    )
    assert archived_tasks == ["Pack boxes"]
    assert await what_hangs_off(world, big_plan_link(big_plan)) == {
        "inbox_tasks": [True],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [True],
        "location_links": [True],
        "publish_entities": [True],
    }
    assert await what_else_hangs_off(world, big_plan) == {
        "milestones": [True],
        "milestone_blocks": [True],
        "time_blocks": [True],
        "time_plan_activities": [],
        "stats": [False],
    }


async def test_a_task_archived_already_is_left_as_it_is(world: World) -> None:
    """And is not counted again."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await world.execute(
        InboxTaskArchiveUseCase, InboxTaskArchiveArgs(ref_id=task.ref_id)
    )

    assert await _archive(world, big_plan) == []


async def test_the_archival_reason_is_passed_down(world: World) -> None:
    """To the big plan and what it owns."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)

    await _archive(world, big_plan, JupiterArchivalReason.GC)

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(
            big_plan.ref_id, allow_archived=True
        )
    assert stored.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.GC


async def test_an_archived_big_plan_is_left_as_it_is(world: World) -> None:
    """And no inbox task is said to have gone with it."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    await _archive(world, big_plan)

    assert await _archive(world, big_plan) == []


async def test_big_plans_that_depended_on_it_no_longer_do(world: World) -> None:
    """The others they depend on stay."""
    big_plan = await a_big_plan(world, "Move house")
    other = await a_big_plan(world, "Sell car")
    dependent = await a_big_plan(
        world, "Throw a party", dependency_ref_ids=[big_plan.ref_id, other.ref_id]
    )

    await _archive(world, big_plan)

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(dependent.ref_id)
    assert stored.dependency_ref_ids == [other.ref_id]
