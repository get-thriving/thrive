"""Tests for making a chapter."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.apps.life_plan.sub.chapters.use_case.create import (
    ChapterCreateArgs,
    ChapterCreateResult,
    ChapterCreateUseCase,
)
from jupiter.core.apps.life_plan.sub.milestones.use_case.archive import (
    MilestoneArchiveArgs,
    MilestoneArchiveUseCase,
)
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
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _create(
    world: World,
    aspect: Aspect,
    start: PartialDate,
    end: PartialDate,
    *,
    as_user: EntityId | None = None,
) -> ChapterCreateResult:
    return await world.execute(
        ChapterCreateUseCase,
        ChapterCreateArgs(
            name=ChapterName("University"),
            aspect_ref_id=aspect.ref_id,
            start_date=start,
            end_date=end,
        ),
        as_user=as_user,
    )


async def test_a_chapter_spans_its_dates_in_the_life_plan(world: World) -> None:
    """Which may be milestones."""
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation", "2012-06-30")

    result = await _create(
        world,
        health,
        PartialDate.from_relative_year(18),
        PartialDate.from_milestone(graduation.ref_id),
    )

    chapter = result.new_chapter
    assert str(chapter.name) == "University"
    assert chapter.aspect_ref_id == health.ref_id
    assert chapter.life_plan.ref_id == (await the_life_plan(world)).ref_id
    assert chapter.end_date == PartialDate.from_milestone(graduation.ref_id)


async def test_dates_outside_the_life_or_out_of_order_are_refused(
    world: World,
) -> None:
    """Before the birthday, after the end, backwards, or at a milestone gone."""
    health = await an_aspect(world, "Health")
    gone = await a_milestone(world, health, "Gone", "2000-01-01")
    await world.execute(
        MilestoneArchiveUseCase, MilestoneArchiveArgs(ref_id=gone.ref_id)
    )

    for start, end in (
        (PartialDate.from_absolute_y(1980), PartialDate.from_absolute_y(2000)),
        (PartialDate.from_absolute_y(2000), PartialDate.from_absolute_y(2095)),
        (PartialDate.from_absolute_y(2010), PartialDate.from_absolute_y(2005)),
        (PartialDate.from_milestone(gone.ref_id), PartialDate.from_end()),
    ):
        with pytest.raises(InputValidationError):
            await _create(world, health, start, end)


async def test_a_chapter_for_someone_elses_aspect_is_refused(world: World) -> None:
    """Their life plan is theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _create(
            world,
            health,
            PartialDate.from_start(),
            PartialDate.from_end(),
            as_user=bob,
        )


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _create(world, health, PartialDate.from_start(), PartialDate.from_end())
