"""Tests for loading a chapter."""

import pytest
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.archive import (
    ChapterArchiveArgs,
    ChapterArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.chapters.use_case.load import (
    ChapterLoadArgs,
    ChapterLoadResult,
    ChapterLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_chapter, an_aspect
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _load(
    world: World,
    chapter: Chapter,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> ChapterLoadResult:
    return await world.execute(
        ChapterLoadUseCase,
        ChapterLoadArgs(ref_id=chapter.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_chapter_comes_with_its_note_and_tags(world: World) -> None:
    """None of either when it has none."""
    health = await an_aspect(world, "Health")
    school = await a_chapter(world, health, "School")
    university = await a_chapter(world, health, "University")
    await dress_up(world, link_to(school), contact=False, location=False)

    dressed = await _load(world, school)
    bare = await _load(world, university)

    assert dressed.chapter.ref_id == school.ref_id
    assert dressed.note is not None
    assert [str(t.name) for t in dressed.tags] == ["home"]
    assert bare.note is None
    assert bare.tags == []


async def test_an_archived_chapter_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    health = await an_aspect(world, "Health")
    school = await a_chapter(world, health, "School")
    await world.execute(ChapterArchiveUseCase, ChapterArchiveArgs(ref_id=school.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, school)
    assert (await _load(world, school, allow_archived=True)).chapter.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    school = await a_chapter(world, health, "School")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, school, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    school = await a_chapter(world, health, "School")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, school)
