"""Tests for loading a milestone of a big plan."""

import pytest
from jupiter.core.apps.big_plans.sub.milestones.use_case.archive import (
    BigPlanMilestoneArchiveArgs,
    BigPlanMilestoneArchiveUseCase,
)
from jupiter.core.apps.big_plans.sub.milestones.use_case.load import (
    BigPlanMilestoneLoadArgs,
    BigPlanMilestoneLoadUseCase,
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
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_milestone_is_loaded_with_its_block(world: World) -> None:
    """The one that shows it on its day."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)

    result = await world.execute(
        BigPlanMilestoneLoadUseCase,
        BigPlanMilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=None),
    )

    assert result.big_plan_milestone == milestone
    assert result.time_event_block == await the_block_of(world, milestone)


async def test_an_archived_milestone_is_loaded_only_when_asked(world: World) -> None:
    """With its archived block."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await world.execute(
        BigPlanMilestoneArchiveUseCase,
        BigPlanMilestoneArchiveArgs(ref_id=milestone.ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            BigPlanMilestoneLoadUseCase,
            BigPlanMilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=False),
        )
    result = await world.execute(
        BigPlanMilestoneLoadUseCase,
        BigPlanMilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=True),
    )

    assert result.big_plan_milestone.archived
    assert result.time_event_block is not None
    assert result.time_event_block.archived


async def test_a_reader_of_the_big_plan_can_load_one(world: World) -> None:
    """But a stranger cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    result = await world.execute(
        BigPlanMilestoneLoadUseCase,
        BigPlanMilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=None),
        as_user=bob,
    )

    assert result.big_plan_milestone == milestone
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanMilestoneLoadUseCase,
            BigPlanMilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=None),
            as_user=carol,
        )
