"""Tests for the service that removes a chore."""

import pytest
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.service.remove import ChoreRemoveService
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_link,
    load_chore_stack,
    plan_chores,
    tasks_of,
    what_else_hangs_off,
)
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, chore: Chore) -> None:
    async with world.uow() as uow:
        await ChoreRemoveService().remove(
            world.domain_context(), uow, NoOpProgressReporter(), chore.ref_id
        )


async def test_a_chore_is_removed_with_all_it_owns(world: World) -> None:
    """Its tasks, time blocks, links, note and publishing."""
    chore = await a_dressed_up_chore(world)

    await _remove(world, chore)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Chore).load_by_id(chore.ref_id, allow_archived=True)
    left = await what_hangs_off(world, chore_link(chore))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, chore_link(chore))
    assert all(found == [] for found in left_else.values()), left_else


async def test_the_time_plan_activities_for_it_and_its_tasks_go(
    world: World,
) -> None:
    """Nothing is left in a plan pointing at what is gone."""
    chore = await a_chore(world)
    time_plan_ref_id = await a_weekly_time_plan(world)
    await plan_chores(world, time_plan_ref_id, chore)
    async with world.uow() as uow:
        planned = await uow.get_for(TimePlanActivity).find_all(time_plan_ref_id)
    assert len(planned) == 2  # The chore, and its task for the week.

    await _remove(world, chore)

    async with world.uow() as uow:
        left = await uow.get_for(TimePlanActivity).find_all(
            time_plan_ref_id, allow_archived=True
        )
    assert left == []


async def test_an_archived_chore_is_removed_too(world: World) -> None:
    """With its archived tasks."""
    chore = await a_chore(world)
    async with world.uow() as uow:
        stored = await uow.get_for(Chore).load_by_id(chore.ref_id)
        await uow.get_for(Chore).save(
            stored.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    await _remove(world, chore)

    assert await tasks_of(world, chore) == []


async def test_its_stack_stays(world: World) -> None:
    """Only the chore goes from it."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)

    await _remove(world, chore)

    assert not (await load_chore_stack(world, stack)).archived
