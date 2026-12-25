"""Tests for finding circles."""

from jupiter.core.apps.prm.sub.circle.use_case.archive import (
    CircleArchiveArgs,
    CircleArchiveUseCase,
)
from jupiter.core.apps.prm.sub.circle.use_case.find import (
    CircleFindArgs,
    CircleFindResult,
    CircleFindUseCase,
)
from jupiter.core.apps.prm.testing.builders import a_circle
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> CircleFindResult:
    return await world.execute(
        CircleFindUseCase,
        CircleFindArgs(allow_archived=allow_archived, filter_ref_ids=filter_ref_ids),
        as_user=as_user,
    )


def _names(result: CircleFindResult) -> set[str]:
    return {str(circle.name) for circle in result.circles}


async def test_ones_circles_are_found_archived_ones_when_asked(world: World) -> None:
    """Besides those every workspace starts with, and filtered by their ids."""
    defaults = _names(await _find(world))
    friends = await a_circle(world)
    chess = await a_circle(world, "Chess club")
    await world.execute(CircleArchiveUseCase, CircleArchiveArgs(ref_id=chess.ref_id))

    assert "Family" in defaults
    assert _names(await _find(world)) - defaults == {"Friends"}
    assert _names(await _find(world, allow_archived=True)) - defaults == {
        "Friends",
        "Chess club",
    }
    assert _names(
        await _find(world, allow_archived=True, filter_ref_ids=[friends.ref_id])
    ) == {"Friends"}


async def test_only_ones_own_circles_are_found(world: World) -> None:
    """Circles are not shared."""
    bob = await another_user(world)
    await a_circle(world)
    await a_circle(world, "Bob's", as_user=bob)

    assert "Bob's" not in _names(await _find(world))
    assert "Friends" not in _names(await _find(world, as_user=bob))
    assert "Bob's" in _names(await _find(world, as_user=bob))


async def test_circles_asked_for_that_are_not_there_are_not_found(
    world: World,
) -> None:
    """Nothing is."""
    assert (await _find(world, filter_ref_ids=[EntityId("999")])).circles == []
