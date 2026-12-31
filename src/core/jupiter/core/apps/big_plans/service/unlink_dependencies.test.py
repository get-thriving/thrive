"""Tests for unlinking the big plans that depend on another."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.unlink_dependencies import (
    BigPlanUnlinkDependenciesService,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def test_the_big_plans_that_depend_on_it_drop_it(world: World) -> None:
    """Archived ones too, and they keep the rest; others are left alone."""
    big_plan = await a_big_plan(world, "Move house")
    other = await a_big_plan(world, "Sell car")
    dependent = await a_big_plan(
        world, "Throw a party", dependency_ref_ids=[other.ref_id, big_plan.ref_id]
    )
    archived = await a_big_plan(
        world, "Paint walls", dependency_ref_ids=[big_plan.ref_id]
    )
    unrelated = await a_big_plan(world, "Buy van", dependency_ref_ids=[other.ref_id])
    async with world.uow() as uow:
        await uow.get_for(BigPlan).save(
            archived.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        await BigPlanUnlinkDependenciesService().unlink_dependencies(
            world.domain_context(), uow, NoOpProgressReporter(), big_plan
        )

    async with world.uow() as uow:
        stored = {
            it.ref_id: it
            for it in await uow.get_for(BigPlan).find_all_generic(
                parent_ref_id=None, allow_archived=True
            )
        }
    assert stored[dependent.ref_id].dependency_ref_ids == [other.ref_id]
    assert stored[archived.ref_id].dependency_ref_ids == []
    assert stored[archived.ref_id].archived
    assert stored[unrelated.ref_id] == unrelated
    assert stored[big_plan.ref_id] == big_plan
