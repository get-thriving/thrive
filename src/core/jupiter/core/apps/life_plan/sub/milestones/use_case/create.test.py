"""Tests for creating a milestone."""

import pytest
from jupiter.core.apps.life_plan.sub.milestones.name import MilestoneName
from jupiter.core.apps.life_plan.testing.builders import (
    a_milestone,
    an_aspect,
    the_life_plan,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_milestone_is_made_for_an_aspect(world: World) -> None:
    """On its day, in the life plan."""
    work = await an_aspect(world, "Work")

    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")

    assert graduation.life_plan.ref_id == (await the_life_plan(world)).ref_id
    assert graduation.name == MilestoneName("Graduation")
    assert graduation.aspect_ref_id == work.ref_id
    assert graduation.date == ADate.from_str("2012-06-30")


@pytest.mark.parametrize("date", ["1990-06-14", "2090-06-16"])
async def test_a_milestone_falls_within_the_life(world: World, date: str) -> None:
    """Not before the birthday, nor after the end."""
    work = await an_aspect(world, "Work")

    with pytest.raises(InputValidationError):
        await a_milestone(world, work, "Out of life", date)


async def test_the_aspect_must_be_ones_own(world: World) -> None:
    """Another user's is refused."""
    bob = await another_user(world, "Bob")
    work = await an_aspect(world, "Work")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_milestone(world, work, "Mine", as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    work = await an_aspect(world, "Work")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await a_milestone(world, work, "Graduation")
