"""Tests for changing a chapter."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.update import (
    ChapterUpdateArgs,
    ChapterUpdateResult,
    ChapterUpdateUseCase,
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
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World,
    chapter: Chapter,
    *,
    name: str | None = None,
    aspect_ref_id: EntityId | None = None,
    start: PartialDate | None = None,
    end: PartialDate | None = None,
    as_user: EntityId | None = None,
) -> ChapterUpdateResult:
    return await world.execute(
        ChapterUpdateUseCase,
        ChapterUpdateArgs(
            ref_id=chapter.ref_id,
            name=(
                UpdateAction.change_to(ChapterName(name))
                if name
                else UpdateAction.do_nothing()
            ),
            aspect_ref_id=(
                UpdateAction.change_to(aspect_ref_id)
                if aspect_ref_id
                else UpdateAction.do_nothing()
            ),
            start_date=(
                UpdateAction.change_to(start) if start else UpdateAction.do_nothing()
            ),
            end_date=UpdateAction.change_to(end) if end else UpdateAction.do_nothing(),
        ),
        as_user=as_user,
    )


async def test_a_chapter_is_renamed_moved_and_given_new_dates(world: World) -> None:
    """Each only when asked."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    graduation = await a_milestone(world, work, "Graduation", "2012-06-30")
    chapter = await a_chapter(world, health, "University")

    renamed = await _update(world, chapter, name="College", aspect_ref_id=work.ref_id)
    redated = await _update(
        world,
        chapter,
        start=PartialDate.from_relative_year(18),
        end=PartialDate.from_milestone(graduation.ref_id),
    )

    assert str(renamed.updated_chapter.name) == "College"
    assert renamed.updated_chapter.aspect_ref_id == work.ref_id
    assert renamed.updated_chapter.start_date == PartialDate.from_start()
    assert redated.updated_chapter.start_date == PartialDate.from_relative_year(18)
    assert redated.updated_chapter.end_date == PartialDate.from_milestone(
        graduation.ref_id
    )
    assert str(redated.updated_chapter.name) == "College"


async def test_dates_that_do_not_fit_are_refused(world: World) -> None:
    """Outside the life, backwards, or at a milestone that is not there."""
    health = await an_aspect(world, "Health")
    chapter = await a_chapter(world, health, "University")

    for start, end in (
        (PartialDate.from_absolute_y(1980), None),
        (None, PartialDate.from_absolute_y(2095)),
        (PartialDate.from_absolute_y(2010), PartialDate.from_absolute_y(2005)),
        (PartialDate.from_milestone(EntityId("999")), None),
    ):
        with pytest.raises(InputValidationError):
            await _update(world, chapter, start=start, end=end)


async def test_only_the_owner_changes_a_chapter(world: World) -> None:
    """Nor can they move it to someone else's aspect."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    bobs = await an_aspect(world, "Reading", as_user=bob)
    chapter = await a_chapter(world, health, "University")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, chapter, name="Mine", as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, chapter, aspect_ref_id=bobs.ref_id)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    chapter = await a_chapter(world, health, "University")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, chapter, name="College")
