"""Tests for changing a milestone of a big plan."""

import pytest
from jupiter.core.apps.big_plans.sub.milestones.use_case.update import (
    BigPlanMilestoneUpdateArgs,
    BigPlanMilestoneUpdateUseCase,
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
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _move_to(ref_id: EntityId, date: str) -> BigPlanMilestoneUpdateArgs:
    return BigPlanMilestoneUpdateArgs(
        ref_id=ref_id,
        date=UpdateAction.change_to(ADate.from_str(date)),
        name=UpdateAction.do_nothing(),
    )


async def test_moving_a_milestone_moves_its_block(world: World) -> None:
    """To the new day."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01")

    result = await world.execute(
        BigPlanMilestoneUpdateUseCase, _move_to(milestone.ref_id, "2026-07-09")
    )

    block = await the_block_of(world, milestone)
    assert result.updated_big_plan_milestone.date == ADate.from_str("2026-07-09")
    assert result.updated_time_event_full_days_block == block
    assert block.start_date == ADate.from_str("2026-07-09")


async def test_renaming_a_milestone_leaves_its_day(world: World) -> None:
    """And its block where it was."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01")

    result = await world.execute(
        BigPlanMilestoneUpdateUseCase,
        BigPlanMilestoneUpdateArgs(
            ref_id=milestone.ref_id,
            date=UpdateAction.do_nothing(),
            name=UpdateAction.change_to(EntityName("Van booked")),
        ),
    )

    assert result.updated_big_plan_milestone.name == EntityName("Van booked")
    assert result.updated_big_plan_milestone.date == ADate.from_str("2026-07-01")
    assert (await the_block_of(world, milestone)).start_date == ADate.from_str(
        "2026-07-01"
    )


async def test_a_milestone_stays_within_the_big_plan(world: World) -> None:
    """Moving it out of the big plan's dates is refused."""
    big_plan = await a_big_plan(
        world,
        actionable_date=ADate.from_str("2026-07-01"),
        due_date=ADate.from_str("2026-07-31"),
    )
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-10")

    with pytest.raises(InputValidationError, match="must be after"):
        await world.execute(
            BigPlanMilestoneUpdateUseCase, _move_to(milestone.ref_id, "2026-06-30")
        )
    with pytest.raises(InputValidationError, match="must be before"):
        await world.execute(
            BigPlanMilestoneUpdateUseCase, _move_to(milestone.ref_id, "2026-08-01")
        )


async def test_a_writer_can_move_one_but_a_reader_cannot(world: World) -> None:
    """Of a big plan shared with them."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01")
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)
    await invite(world, big_plan_link(big_plan), carol, level=AccessLevel.READER)

    await world.execute(
        BigPlanMilestoneUpdateUseCase,
        _move_to(milestone.ref_id, "2026-07-02"),
        as_user=bob,
    )

    assert (await the_block_of(world, milestone)).start_date == ADate.from_str(
        "2026-07-02"
    )
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            BigPlanMilestoneUpdateUseCase,
            _move_to(milestone.ref_id, "2026-07-03"),
            as_user=carol,
        )
