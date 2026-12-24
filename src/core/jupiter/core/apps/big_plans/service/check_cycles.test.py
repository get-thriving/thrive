"""Tests for finding cycles in the dependencies of big plans."""

import dataclasses

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.check_cycles import (
    BigPlanCheckCyclesService,
    BigPlanDependenciesHaveCyclesError,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def _depending_on(big_plan: BigPlan, *others: BigPlan | EntityId) -> BigPlan:
    """The big plan, as an update would leave it before it is saved."""
    return dataclasses.replace(
        big_plan,
        dependency_ref_ids=[
            other.ref_id if isinstance(other, BigPlan) else other for other in others
        ],
    )


async def _check(world: World, big_plan: BigPlan) -> None:
    async with world.uow() as uow:
        await BigPlanCheckCyclesService().check_for_cycles(uow, big_plan)


async def test_a_chain_has_no_cycle(world: World) -> None:
    """Nor does a diamond, where two paths meet again."""
    bottom = await a_big_plan(world, "Bottom")
    left = await a_big_plan(world, "Left", dependency_ref_ids=[bottom.ref_id])
    right = await a_big_plan(world, "Right", dependency_ref_ids=[bottom.ref_id])
    top = await a_big_plan(world, "Top")

    await _check(world, _depending_on(top, left, right))
    await _check(world, _depending_on(top, left, bottom))


async def test_a_dependency_that_leads_back_is_a_cycle(world: World) -> None:
    """However far round it goes."""
    first = await a_big_plan(world, "First")
    second = await a_big_plan(world, "Second", dependency_ref_ids=[first.ref_id])
    third = await a_big_plan(world, "Third", dependency_ref_ids=[second.ref_id])

    with pytest.raises(BigPlanDependenciesHaveCyclesError):
        await _check(world, _depending_on(first, third))


async def test_a_dependency_that_is_gone_drops_out(world: World) -> None:
    """It leads nowhere."""
    big_plan = await a_big_plan(world)

    await _check(world, _depending_on(big_plan, EntityId("9999")))
