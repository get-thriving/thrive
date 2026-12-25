"""Tests for renaming and moving a directory."""

import pytest
from jupiter.core.apps.docs.sub.dir.name import DirName
from jupiter.core.apps.docs.sub.dir.use_case.update import (
    DirUpdateArgs,
    DirUpdateResult,
    DirUpdateUseCase,
)
from jupiter.core.apps.docs.testing.builders import (
    a_dir,
    a_tree,
    dir_link,
    doc_link,
    the_root_dir,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
    workspace_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    ref_id: EntityId,
    *,
    name: str | None = None,
    parent: EntityId | None = None,
    as_user: EntityId | None = None,
) -> DirUpdateResult:
    return await world.execute(
        DirUpdateUseCase,
        DirUpdateArgs(
            ref_id=ref_id,
            name=(
                UpdateAction.change_to(DirName(name))
                if name is not None
                else UpdateAction.do_nothing()
            ),
            parent_dir_ref_id=(
                UpdateAction.change_to(parent)
                if parent is not None
                else UpdateAction.do_nothing()
            ),
        ),
        as_user=as_user,
    )


async def test_a_directory_is_renamed(world: World) -> None:
    """Where it is."""
    recipes, *_ = await a_tree(world)

    result = await _update(world, recipes.ref_id, name="Cooking")

    assert str(result.updated_dir.name) == "Cooking"
    assert result.updated_dir.parent_dir_ref_id == recipes.parent_dir_ref_id


async def test_a_directory_moved_takes_the_rights_of_where_it_goes(
    world: World,
) -> None:
    """And drops those of where it was, for all in it."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, cakes, _, sponge = await a_tree(world)
    notes = await a_dir(world, (await the_root_dir(world)).ref_id, "Notes")
    await invite(world, dir_link(recipes), bob)
    await invite(world, dir_link(notes), carol)

    result = await _update(world, cakes.ref_id, parent=notes.ref_id)

    assert result.updated_dir.parent_dir_ref_id == notes.ref_id
    for link in (dir_link(cakes), doc_link(sponge)):
        assert await status_of(world, link, bob) is None
        carols = await status_of(world, link, carol)
        assert carols is not None
        assert carols.access_level == AccessLevel.READER


async def test_it_cannot_go_into_itself(world: World) -> None:
    """Nor into what is in it."""
    recipes, cakes, *_ = await a_tree(world)

    for parent in (recipes, cakes):
        with pytest.raises(InputValidationError, match="cycle"):
            await _update(world, recipes.ref_id, parent=parent.ref_id)


async def test_the_root_directory_stays_as_it_is(world: World) -> None:
    """It is neither renamed nor moved."""
    root = await the_root_dir(world)

    with pytest.raises(InputValidationError, match="root directory"):
        await _update(world, root.ref_id, name="Everything")


async def test_a_writer_moves_it_only_where_they_can_write(world: World) -> None:
    """Within the owner's docs; not into their own, nor where they only read."""
    bob = await another_user(world)
    recipes, cakes, *_ = await a_tree(world)
    root = await the_root_dir(world)
    notes = await a_dir(world, root.ref_id, "Notes")
    archive = await a_dir(world, root.ref_id, "Archive")
    await invite(world, dir_link(recipes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(notes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(archive), bob)
    bobs_root = await the_root_dir(world, await workspace_of(world, bob))
    bobs = await a_dir(world, bobs_root.ref_id, "Bob's", as_user=bob)

    renamed = await _update(world, cakes.ref_id, name="Tarts", as_user=bob)
    assert str(renamed.updated_dir.name) == "Tarts"
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, cakes.ref_id, parent=archive.ref_id, as_user=bob)
    with pytest.raises(InputValidationError, match="different doc collection"):
        await _update(world, cakes.ref_id, parent=bobs.ref_id, as_user=bob)
    moved = await _update(world, cakes.ref_id, parent=notes.ref_id, as_user=bob)
    assert moved.updated_dir.parent_dir_ref_id == notes.ref_id
