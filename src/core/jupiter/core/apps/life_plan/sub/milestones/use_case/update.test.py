"""Tests for changing a milestone."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.milestones.name import MilestoneName
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.update import (
    MilestoneUpdateArgs,
    MilestoneUpdateResult,
    MilestoneUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_milestone,
    an_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World,
    milestone: Milestone,
    *,
    name: str | None = None,
    date: str | None = None,
    aspect_ref_id: EntityId | None = None,
    as_user: EntityId | None = None,
) -> MilestoneUpdateResult:
    return await world.execute(
        MilestoneUpdateUseCase,
        MilestoneUpdateArgs(
            ref_id=milestone.ref_id,
            name=(
                UpdateAction.change_to(MilestoneName(name))
                if name
                else UpdateAction.do_nothing()
            ),
            date=(
                UpdateAction.change_to(ADate.from_str(date))
                if date
                else UpdateAction.do_nothing()
            ),
            aspect_ref_id=(
                UpdateAction.change_to(aspect_ref_id)
                if aspect_ref_id
                else UpdateAction.do_nothing()
            ),
        ),
        as_user=as_user,
    )


async def _stored(world: World, milestone: Milestone) -> Milestone:
    async with world.uow() as uow:
        return await uow.get_for(Milestone).load_by_id(milestone.ref_id)


async def test_a_milestone_is_renamed_redated_and_moved(world: World) -> None:
    """Each only when asked."""
    work = await an_aspect(world, "Work")
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")

    renamed = await _update(world, graduation, name="Commencement")
    moved = await _update(
        world, graduation, date="2013-07-01", aspect_ref_id=health.ref_id
    )

    assert str(renamed.updated_milestone.name) == "Commencement"
    assert renamed.updated_milestone.date == ADate.from_str("2012-06-30")
    assert moved.updated_milestone.date == ADate.from_str("2013-07-01")
    assert moved.updated_milestone.aspect_ref_id == health.ref_id
    assert str(moved.updated_milestone.name) == "Commencement"


@pytest.mark.parametrize("date", ["1990-06-14", "2090-06-16"])
async def test_a_milestone_stays_within_the_life(world: World, date: str) -> None:
    """Not before the birthday, nor after the end."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")

    with pytest.raises(InputValidationError):
        await _update(world, graduation, date=date)
    assert (await _stored(world, graduation)).date == ADate.from_str("2012-06-30")


async def test_a_new_day_must_keep_its_chapters_in_order(world: World) -> None:
    """A chapter ending at it cannot then end before it starts; one that fits can."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")
    await a_chapter(
        world,
        work,
        "University",
        start=PartialDate.from_absolute_y(2008),
        end=PartialDate.from_milestone(graduation.ref_id),
    )
    await a_chapter(
        world, work, "Career", start=PartialDate.from_milestone(graduation.ref_id)
    )

    with pytest.raises(InputValidationError):
        await _update(world, graduation, date="2005-06-30")
    assert (await _stored(world, graduation)).date == ADate.from_str("2012-06-30")
    await _update(world, graduation, date="2011-06-30")
    assert (await _stored(world, graduation)).date == ADate.from_str("2011-06-30")


async def test_only_the_owner_changes_a_milestone(world: World) -> None:
    """Nor can they move it to someone else's aspect."""
    bob = await another_user(world, "Bob")
    work = await an_aspect(world, "Work")
    reading = await an_aspect(world, "Reading", as_user=bob)
    graduation = await a_milestone(world, work, "Graduation")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, graduation, name="Mine", as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, graduation, aspect_ref_id=reading.ref_id)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, graduation, name="Commencement")
