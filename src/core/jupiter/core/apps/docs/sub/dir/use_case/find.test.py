"""Tests for finding directories."""

from jupiter.core.apps.docs.sub.dir.use_case.archive import (
    DirArchiveArgs,
    DirArchiveUseCase,
)
from jupiter.core.apps.docs.sub.dir.use_case.find import (
    DirFindArgs,
    DirFindResult,
    DirFindUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_dir, a_tree, dir_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool = False,
    include_tags: bool | None = None,
    as_user: EntityId | None = None,
) -> DirFindResult:
    return await world.execute(
        DirFindUseCase,
        DirFindArgs(allow_archived=allow_archived, include_tags=include_tags),
        as_user=as_user,
    )


def _names(result: DirFindResult) -> list[str]:
    return [str(entry.dir.name) for entry in result.entries]


async def test_the_directories_are_found_by_name_with_their_tags(
    world: World,
) -> None:
    """The root one too, tags unless asked not to."""
    _, cakes, *_ = await a_tree(world)
    await dress_up(world, dir_link(cakes), contact=False, location=False, note=False)

    result = await _find(world)
    bare = await _find(world, include_tags=False)

    by_name = {str(entry.dir.name): entry for entry in result.entries}
    assert sorted(by_name) == _names(result)
    assert {"Recipes", "Cakes"} <= set(by_name)
    assert [str(tag.name) for tag in by_name["Cakes"].tags] == ["home"]
    assert by_name["Recipes"].owner.ref_id == world.user_ref_id
    assert by_name["Recipes"].access_status.access_level == AccessLevel.OWNER
    assert all(entry.tags == [] for entry in bare.entries)


async def test_archived_directories_are_found_when_asked(world: World) -> None:
    """With all that was in them."""
    recipes, *_ = await a_tree(world)
    await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id))

    assert {"Recipes", "Cakes"}.isdisjoint(_names(await _find(world)))
    assert {"Recipes", "Cakes"} <= set(_names(await _find(world, allow_archived=True)))


async def test_shared_directories_are_found_by_who_they_are_shared_with(
    world: World,
) -> None:
    """With all that is in them, but not the rest of the owner's."""
    bob = await another_user(world)
    recipes, *_ = await a_tree(world)
    await a_dir(world, recipes.parent_dir_ref_id or recipes.ref_id, "Notes")
    await invite(world, dir_link(recipes), bob)

    result = await _find(world, as_user=bob)

    shared = {
        str(entry.dir.name): entry
        for entry in result.entries
        if entry.owner.ref_id == world.user_ref_id
    }
    assert sorted(shared) == ["Cakes", "Recipes"]
    assert shared["Cakes"].access_status.access_level == AccessLevel.READER
