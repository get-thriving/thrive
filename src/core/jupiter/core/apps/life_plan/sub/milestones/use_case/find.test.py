"""Tests for finding the milestones of a life plan."""

import pytest
from jupiter.core.apps.life_plan.sub.milestones.use_case.archive import (
    MilestoneArchiveArgs,
    MilestoneArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.milestones.use_case.find import (
    MilestoneFindArgs,
    MilestoneFindResult,
    MilestoneFindUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_milestone, an_aspect
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    include_notes: bool | None = None,
    include_tags: bool | None = None,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> MilestoneFindResult:
    return await world.execute(
        MilestoneFindUseCase,
        MilestoneFindArgs(
            allow_archived=allow_archived,
            include_notes=include_notes,
            include_tags=include_tags,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_milestones_of_the_life_plan_are_found(world: World) -> None:
    """With the birth; archived ones only when asked; only those asked for."""
    birth = {e.milestone.ref_id for e in (await _find(world)).entries}
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    wedding = await a_milestone(world, health, "Wedding")
    first_job = await a_milestone(world, health, "First job")
    await world.execute(
        MilestoneArchiveUseCase, MilestoneArchiveArgs(ref_id=first_job.ref_id)
    )

    live = await _find(world)
    everything = await _find(world, allow_archived=True)
    some = await _find(world, filter_ref_ids=[wedding.ref_id, first_job.ref_id])

    assert len(birth) == 1
    assert {e.milestone.ref_id for e in live.entries} == birth | {
        graduation.ref_id,
        wedding.ref_id,
    }
    assert {e.milestone.ref_id for e in everything.entries} == birth | {
        graduation.ref_id,
        wedding.ref_id,
        first_job.ref_id,
    }
    assert [e.milestone.ref_id for e in some.entries] == [wedding.ref_id]
    assert all(e.note is None and e.tags == [] for e in live.entries)


async def test_notes_and_tags_come_when_asked(world: World) -> None:
    """Of the milestones that have them."""
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    await a_milestone(world, health, "Wedding")
    await dress_up(world, link_to(graduation), contact=False, location=False)

    result = await _find(world, include_notes=True, include_tags=True)

    by_ref_id = {e.milestone.ref_id: e for e in result.entries}
    assert by_ref_id[graduation.ref_id].note is not None
    assert [str(t.name) for t in by_ref_id[graduation.ref_id].tags] == ["home"]
    assert sum(1 for e in result.entries if e.note is not None) == 1


async def test_another_user_finds_only_their_own(world: World) -> None:
    """Even when they name the milestones of others."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    reading = await an_aspect(world, "Reading", as_user=bob)
    bobs = await a_milestone(world, reading, "First book", as_user=bob)

    result = await _find(world, as_user=bob)
    named = await _find(world, filter_ref_ids=[graduation.ref_id], as_user=bob)

    assert bobs.ref_id in {e.milestone.ref_id for e in result.entries}
    assert all(
        e.milestone.life_plan.ref_id == bobs.life_plan.ref_id for e in result.entries
    )
    assert named.entries == []


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world)
