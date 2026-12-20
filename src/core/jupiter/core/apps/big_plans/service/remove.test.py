"""Tests for removing a big plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.remove import BigPlanRemoveService
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
    what_else_hangs_off,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.apps.time_plans.use_case.associate_inbox_task_with_plan import (
    TimePlanAssociateInboxTaskWithPlanArgs,
    TimePlanAssociateInboxTaskWithPlanUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, big_plan: BigPlan) -> None:
    async with world.uow() as uow:
        await BigPlanRemoveService().remove(
            world.domain_context(), uow, NoOpProgressReporter(), big_plan.ref_id
        )


async def test_a_big_plan_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing it had is left behind, its stats included."""
    big_plan, milestone = await a_dressed_up_big_plan(world)
    await a_big_plan_task(world, big_plan)

    await _remove(world, big_plan)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(BigPlan).load_by_id(big_plan.ref_id, allow_archived=True)
    left = await what_hangs_off(world, big_plan_link(big_plan))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, big_plan)
    assert all(found == [] for found in left_else.values()), left_else


async def test_the_time_plan_activities_for_it_and_its_tasks_go_too(
    world: World,
) -> None:
    """A time plan does not keep pointing at what is gone."""
    time_plan_ref_id = await a_weekly_time_plan(world)
    big_plan = await a_big_plan(
        world,
        time_plan_ref_id=time_plan_ref_id,
        time_plan_activity_kind=TimePlanActivityKind.FINISH,
        time_plan_activity_feasability=TimePlanActivityFeasability.MUST_DO,
    )
    task = await a_big_plan_task(world, big_plan)
    await world.execute(
        TimePlanAssociateInboxTaskWithPlanUseCase,
        TimePlanAssociateInboxTaskWithPlanArgs(
            inbox_task_ref_id=task.ref_id,
            time_plan_ref_ids=[time_plan_ref_id],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    async with world.uow() as uow:
        planned = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=None, allow_archived=True
        )
    assert len(planned) == 2

    await _remove(world, big_plan)

    async with world.uow() as uow:
        activities = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=None, allow_archived=True
        )
    assert activities == []


async def test_an_archived_big_plan_is_removed_too(world: World) -> None:
    """Removing comes after archiving as often as not."""
    big_plan = await a_big_plan(world)
    async with world.uow() as uow:
        await uow.get_for(BigPlan).save(
            big_plan.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    await _remove(world, big_plan)

    async with world.uow() as uow:
        assert (
            await uow.get_for(BigPlan).find_all_generic(
                parent_ref_id=None, allow_archived=True
            )
            == []
        )


async def test_big_plans_that_depended_on_it_no_longer_do(world: World) -> None:
    """Archived ones included."""
    big_plan = await a_big_plan(world, "Move house")
    dependent = await a_big_plan(
        world, "Throw a party", dependency_ref_ids=[big_plan.ref_id]
    )

    await _remove(world, big_plan)

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(dependent.ref_id)
    assert stored.dependency_ref_ids == []
