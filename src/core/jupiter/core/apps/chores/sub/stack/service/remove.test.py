"""Tests for the service that removes a chore stack."""

import pytest
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.remove import ChoreStackRemoveService
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_link,
    chore_stack_link,
    load_chore,
    plan_chore_stacks,
    what_else_hangs_off,
)
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, stack: ChoreStack) -> None:
    async with world.uow() as uow:
        await ChoreStackRemoveService().remove(
            world.domain_context(), uow, NoOpProgressReporter(), stack.ref_id
        )


async def test_a_stack_is_removed_with_all_it_owns(world: World) -> None:
    """Its links, note and publishing."""
    stack = await a_chore_stack(world)
    await dress_up(world, chore_stack_link(stack), publish=True)

    await _remove(world, stack)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(ChoreStack).load_by_id(stack.ref_id, allow_archived=True)
    left = await what_hangs_off(world, chore_stack_link(stack))
    assert all(found == [] for found in left.values()), left


async def test_the_plans_let_go_of_it_and_its_chores_stay(world: World) -> None:
    """Its activities go; its chores, theirs, and their tasks stay."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    time_plan_ref_id = await a_weekly_time_plan(world)
    await plan_chore_stacks(world, time_plan_ref_id, stack)
    planned_chore = (await what_else_hangs_off(world, chore_link(chore)))[
        "time_plan_activities"
    ]

    await _remove(world, stack)

    left = await what_else_hangs_off(world, chore_stack_link(stack))
    assert left["time_plan_activities"] == []
    assert (await what_else_hangs_off(world, chore_link(chore)))[
        "time_plan_activities"
    ] == planned_chore
    stayed = await load_chore(world, chore)
    assert stayed.stack_ref_id is None
    assert (await what_hangs_off(world, chore_link(chore)))["inbox_tasks"] == [False]
