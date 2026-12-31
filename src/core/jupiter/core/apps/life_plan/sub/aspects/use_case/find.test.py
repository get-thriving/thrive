"""Tests for finding the aspects of a life plan."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.find import (
    AspectFindArgs,
    AspectFindResult,
    AspectFindUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, the_root_aspect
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
) -> AspectFindResult:
    return await world.execute(
        AspectFindUseCase,
        AspectFindArgs(
            allow_archived=allow_archived,
            include_notes=include_notes,
            include_tags=include_tags,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_aspects_of_the_life_plan_are_found(world: World) -> None:
    """The root too; archived ones only when asked; only those asked for."""
    root = await the_root_aspect(world)
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    old = await an_aspect(world, "Old")
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=old.ref_id))

    live = await _find(world)
    everything = await _find(world, allow_archived=True)
    some = await _find(world, filter_ref_ids=[work.ref_id, old.ref_id])

    assert {e.aspect.ref_id for e in live.entries} == {
        root.ref_id,
        health.ref_id,
        work.ref_id,
    }
    assert old.ref_id in {e.aspect.ref_id for e in everything.entries}
    assert [e.aspect.ref_id for e in some.entries] == [work.ref_id]
    assert all(e.note is None and e.tags == [] for e in live.entries)


async def test_notes_and_tags_come_when_asked(world: World) -> None:
    """Of the aspects that have them."""
    health = await an_aspect(world, "Health")
    await an_aspect(world, "Work")
    await dress_up(world, link_to(health), contact=False, location=False)

    result = await _find(world, include_notes=True, include_tags=True)

    by_ref_id = {e.aspect.ref_id: e for e in result.entries}
    assert by_ref_id[health.ref_id].note is not None
    assert [str(t.name) for t in by_ref_id[health.ref_id].tags] == ["home"]
    assert sum(1 for e in result.entries if e.note is not None) == 1


async def test_another_user_finds_only_their_own(world: World) -> None:
    """Even when they name the aspects of others."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    bobs = await an_aspect(world, "Reading", as_user=bob)

    result = await _find(world, as_user=bob)
    named = await _find(world, filter_ref_ids=[health.ref_id], as_user=bob)

    assert bobs.ref_id in {e.aspect.ref_id for e in result.entries}
    assert health.ref_id not in {e.aspect.ref_id for e in result.entries}
    assert named.entries == []


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world)
