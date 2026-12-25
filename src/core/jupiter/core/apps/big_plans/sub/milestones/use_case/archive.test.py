"""Tests for archiving a milestone of a big plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.apps.big_plans.sub.milestones.use_case.archive import (
    BigPlanMilestoneArchiveArgs,
    BigPlanMilestoneArchiveUseCase,
)
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_milestone,
    big_plan_link,
    the_block_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_milestone_is_archived_with_its_block(world: World) -> None:
    """It leaves the calendar; the big plan stays."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)

    await world.execute(
        BigPlanMilestoneArchiveUseCase,
        BigPlanMilestoneArchiveArgs(ref_id=milestone.ref_id),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlanMilestone).load_by_id(
            milestone.ref_id, allow_archived=True
        )
        stored_big_plan = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored.archived
    assert (await the_block_of(world, milestone)).archived
    assert not stored_big_plan.archived


async def test_a_writer_can_archive_one(world: World) -> None:
    """Of a big plan shared with them."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)

    await world.execute(
        BigPlanMilestoneArchiveUseCase,
        BigPlanMilestoneArchiveArgs(ref_id=milestone.ref_id),
        as_user=bob,
    )

    assert (await the_block_of(world, milestone)).archived


async def test_a_reader_cannot_archive_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanMilestoneArchiveUseCase,
            BigPlanMilestoneArchiveArgs(ref_id=milestone.ref_id),
            as_user=bob,
        )


async def test_a_stranger_cannot_archive_one(world: World) -> None:
    """Nor learn it exists."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanMilestoneArchiveUseCase,
            BigPlanMilestoneArchiveArgs(ref_id=milestone.ref_id),
            as_user=bob,
        )
