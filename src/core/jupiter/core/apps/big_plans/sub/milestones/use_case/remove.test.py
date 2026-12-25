"""Tests for removing a milestone of a big plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.apps.big_plans.sub.milestones.use_case.remove import (
    BigPlanMilestoneRemoveArgs,
    BigPlanMilestoneRemoveUseCase,
)
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_milestone,
    big_plan_link,
    what_else_hangs_off,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_milestone_is_removed_with_its_block(world: World) -> None:
    """The big plan and its other milestones stay."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01")
    other = await a_milestone(world, big_plan.ref_id, "2026-07-02")

    await world.execute(
        BigPlanMilestoneRemoveUseCase,
        BigPlanMilestoneRemoveArgs(ref_id=milestone.ref_id),
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(BigPlanMilestone).load_by_id(
                milestone.ref_id, allow_archived=True
            )
        assert await uow.get_for(BigPlanMilestone).load_by_id(other.ref_id) == other
        await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    left = await what_else_hangs_off(world, big_plan)
    assert left["milestones"] == [False]
    assert left["milestone_blocks"] == [False]


async def test_a_reader_cannot_remove_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanMilestoneRemoveUseCase,
            BigPlanMilestoneRemoveArgs(ref_id=milestone.ref_id),
            as_user=bob,
        )
