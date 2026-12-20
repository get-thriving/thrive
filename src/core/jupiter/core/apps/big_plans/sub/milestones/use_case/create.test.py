"""Tests for adding a milestone to a big plan."""

import pytest
from jupiter.core.apps.big_plans.sub.milestones.root import (
    BigPlanMilestoneAlreadyExistsForDateError,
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
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _time_event_domain_ref_id(world: World) -> EntityId:
    async with world.uow() as uow:
        domain = await uow.get_for(TimeEventDomain).load_by_parent(
            world.workspace_ref_id
        )
    return domain.ref_id


async def test_a_milestone_is_shown_on_its_day(world: World) -> None:
    """By a one day block in the calendar of the big plan's workspace."""
    big_plan = await a_big_plan(world)

    milestone = await a_milestone(world, big_plan.ref_id, "2026-07-01", "Packed")

    block = await the_block_of(world, milestone)
    assert milestone.big_plan.ref_id == big_plan.ref_id
    assert milestone.date == ADate.from_str("2026-07-01")
    assert milestone.name == EntityName("Packed")
    assert block.start_date == ADate.from_str("2026-07-01")
    assert block.duration_days == 1
    assert block.time_event_domain.ref_id == await _time_event_domain_ref_id(world)


async def test_a_milestone_falls_within_the_big_plan(world: World) -> None:
    """From the day it is actionable to the day it is due, both included."""
    big_plan = await a_big_plan(
        world,
        actionable_date=ADate.from_str("2026-07-01"),
        due_date=ADate.from_str("2026-07-31"),
    )
    await a_milestone(world, big_plan.ref_id, "2026-07-01")
    await a_milestone(world, big_plan.ref_id, "2026-07-31")

    with pytest.raises(InputValidationError, match="must be after"):
        await a_milestone(world, big_plan.ref_id, "2026-06-30")
    with pytest.raises(InputValidationError, match="must be before"):
        await a_milestone(world, big_plan.ref_id, "2026-08-01")


async def test_a_big_plan_has_one_milestone_a_day(world: World) -> None:
    """Another big plan can have one that day too."""
    big_plan = await a_big_plan(world)
    other = await a_big_plan(world, "Sell car")
    await a_milestone(world, big_plan.ref_id, "2026-07-01")
    await a_milestone(world, other.ref_id, "2026-07-01")

    with pytest.raises(BigPlanMilestoneAlreadyExistsForDateError):
        await a_milestone(world, big_plan.ref_id, "2026-07-01", "Again")


async def test_a_writer_adds_one_to_the_owners_calendar(world: World) -> None:
    """The block goes with the big plan, not with whoever adds the milestone."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)

    milestone = await a_milestone(world, big_plan.ref_id, as_user=bob)

    block = await the_block_of(world, milestone)
    assert block.time_event_domain.ref_id == await _time_event_domain_ref_id(world)


async def test_a_reader_cannot_add_one(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_milestone(world, big_plan.ref_id, as_user=bob)


async def test_without_big_plans_there_are_no_milestones(world: World) -> None:
    """The feature is off for the workspace."""
    big_plan = await a_big_plan(world)
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await a_milestone(world, big_plan.ref_id)
