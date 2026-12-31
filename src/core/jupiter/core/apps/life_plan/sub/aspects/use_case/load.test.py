"""Tests for loading an aspect."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.load import (
    AspectLoadArgs,
    AspectLoadResult,
    AspectLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect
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
    aspect: Aspect,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> AspectLoadResult:
    return await world.execute(
        AspectLoadUseCase,
        AspectLoadArgs(ref_id=aspect.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_an_aspect_comes_with_its_note_and_tags(world: World) -> None:
    """None of either when it has none."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    await dress_up(world, link_to(health), contact=False, location=False)

    dressed = await _load(world, health)
    bare = await _load(world, work)

    assert dressed.aspect.ref_id == health.ref_id
    assert dressed.note is not None
    assert [str(t.name) for t in dressed.tags] == ["home"]
    assert bare.note is None
    assert bare.tags == []


async def test_an_archived_aspect_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    health = await an_aspect(world, "Health")
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=health.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, health)
    assert (await _load(world, health, allow_archived=True)).aspect.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, health, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, health)
