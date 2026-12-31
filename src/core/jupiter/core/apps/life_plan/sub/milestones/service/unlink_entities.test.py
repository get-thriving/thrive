"""Tests for unlinking the chapters that start or end at a milestone."""

from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.archive import (
    ChapterArchiveArgs,
    ChapterArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.milestones.service.unlink_entities import (
    MilestoneUnlinkEntitiesService,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_milestone,
    an_aspect,
    the_life_plan,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _stored(world: World, chapter: Chapter) -> Chapter:
    async with world.uow() as uow:
        return await uow.get_for(Chapter).load_by_id(
            chapter.ref_id, allow_archived=True
        )


async def test_chapters_at_the_milestone_get_its_day_instead(world: World) -> None:
    """At their start or their end, archived chapters too; the rest are untouched."""
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")
    retirement = await a_milestone(world, work, "Retirement", "2055-06-30")
    university = await a_chapter(
        world, work, "University", end=PartialDate.from_milestone(graduation.ref_id)
    )
    career = await a_chapter(
        world,
        work,
        "Career",
        start=PartialDate.from_milestone(graduation.ref_id),
        end=PartialDate.from_milestone(retirement.ref_id),
    )
    internship = await a_chapter(
        world, work, "Internship", start=PartialDate.from_milestone(graduation.ref_id)
    )
    await world.execute(
        ChapterArchiveUseCase, ChapterArchiveArgs(ref_id=internship.ref_id)
    )
    childhood = await a_chapter(
        world, work, "Childhood", end=PartialDate.from_absolute_y(2008)
    )
    childhood_before = await _stored(world, childhood)

    async with world.uow() as uow:
        await MilestoneUnlinkEntitiesService().unlink_entities(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            graduation,
        )

    on_the_day = PartialDate.from_absolute_ymd(2012, 6, 30)
    assert (await _stored(world, university)).end_date == on_the_day
    stored_career = await _stored(world, career)
    assert stored_career.start_date == on_the_day
    assert stored_career.end_date == PartialDate.from_milestone(retirement.ref_id)
    assert (await _stored(world, internship)).start_date == on_the_day
    assert (await _stored(world, childhood)).version == childhood_before.version
