"""Tests for removing an inbox task."""

from jupiter.core.apps.big_plans.stats import BigPlanStatsRepository
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
    plan_in_a_week,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _is_gone(world: World, task: InboxTask) -> bool:
    async with world.uow() as uow:
        found = await uow.get_for(InboxTask).load_optional_by_id(
            task.ref_id, allow_archived=True
        )
    return found is None


async def test_a_task_is_removed_for_good(world: World) -> None:
    """With nothing else to update for a chore's task."""
    task = await a_chore_task(world)

    async with world.uow() as uow:
        await InboxTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    assert await _is_gone(world, task)


async def test_removing_a_big_plans_task_updates_its_stats(world: World) -> None:
    """The plan has one task less."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    async with world.uow() as uow:
        before = (await uow.get(BigPlanStatsRepository).find_all([big_plan.ref_id]))[0]

    async with world.uow() as uow:
        await InboxTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    async with world.uow() as uow:
        after = (await uow.get(BigPlanStatsRepository).find_all([big_plan.ref_id]))[0]
    assert await _is_gone(world, task)
    assert after.all_inbox_tasks_cnt == before.all_inbox_tasks_cnt - 1


async def test_the_task_leaves_the_time_plans_it_was_in(world: World) -> None:
    """Its activities there go with it."""
    task = await a_chore_task(world)
    time_plan_ref_id = await plan_in_a_week(world, task)

    async def activities() -> list[TimePlanActivity]:
        async with world.uow() as uow:
            return await uow.get_for(TimePlanActivity).find_all_generic(
                parent_ref_id=time_plan_ref_id,
                allow_archived=True,
                target=EntityLink.std("InboxTask", task.ref_id),
            )

    assert len(await activities()) == 1
    async with world.uow() as uow:
        await InboxTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    assert await activities() == []
