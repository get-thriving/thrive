"""Tests for archiving a chapter."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.archive import (
    ChapterArchiveArgs,
    ChapterArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_chapter, an_aspect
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
    world: World, chapter: Chapter, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        ChapterArchiveUseCase,
        ChapterArchiveArgs(ref_id=chapter.ref_id),
        as_user=as_user,
    )


async def _stored(world: World, chapter: Chapter) -> Chapter | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(Chapter).load_by_id(
                chapter.ref_id, allow_archived=True
            )
        except EntityNotFoundError:
            return None


async def test_a_chapter_goes_and_what_was_in_it_stays(world: World) -> None:
    """Without the chapter; what hangs off it goes too."""
    health = await an_aspect(world, "Health")
    chapter = await a_chapter(world, health, "University")
    big_plan = await a_big_plan(
        world, "Graduate", aspect_ref_id=health.ref_id, chapter_ref_id=chapter.ref_id
    )
    await dress_up(world, link_to(chapter), contact=False, location=False)

    await _archive(world, chapter)

    async with world.uow() as uow:
        stored_big_plan = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored_big_plan.chapter_ref_id is None
    assert stored_big_plan.aspect_ref_id == health.ref_id
    stored = await _stored(world, chapter)
    assert stored is not None
    assert stored.archived
    hanging = await what_hangs_off(world, link_to(chapter))
    assert hanging["notes"] == [True]
    assert hanging["tag_links"] == [True]


async def test_only_the_owner_archives_a_chapter(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    chapter = await a_chapter(world, health, "University")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, chapter, as_user=bob)

    stored = await _stored(world, chapter)
    assert stored is not None
    assert not stored.archived


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    chapter = await a_chapter(world, health, "University")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, chapter)
