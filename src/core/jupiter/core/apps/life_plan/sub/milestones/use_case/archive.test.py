"""Tests for archiving a milestone."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.archive import (
    MilestoneArchiveArgs,
    MilestoneArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_milestone,
    an_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _archive(
    world: World, milestone: Milestone, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        MilestoneArchiveUseCase,
        MilestoneArchiveArgs(ref_id=milestone.ref_id),
        as_user=as_user,
    )


async def _stored(world: World, milestone: Milestone) -> Milestone | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(Milestone).load_by_id(
                milestone.ref_id, allow_archived=True
            )
        except EntityNotFoundError:
            return None


async def test_a_milestone_goes_and_its_chapters_keep_its_day(world: World) -> None:
    """What hangs off the milestone goes too."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")
    university = await a_chapter(
        world, work, "University", end=PartialDate.from_milestone(graduation.ref_id)
    )
    await dress_up(world, link_to(graduation), contact=False, location=False)

    await _archive(world, graduation)

    async with world.uow() as uow:
        stored_university = await uow.get_for(Chapter).load_by_id(university.ref_id)
    assert stored_university.end_date == PartialDate.from_absolute_ymd(2012, 6, 30)
    stored = await _stored(world, graduation)
    assert stored is not None
    assert stored.archived
    hanging = await what_hangs_off(world, link_to(graduation))
    assert hanging["notes"] == [True]
    assert hanging["tag_links"] == [True]


async def test_only_the_owner_archives_a_milestone(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, graduation, as_user=bob)

    stored = await _stored(world, graduation)
    assert stored is not None
    assert not stored.archived


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, graduation)
