"""Tests for renaming and moving a doc."""

import pytest
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.use_case.update import (
    DocUpdateArgs,
    DocUpdateResult,
    DocUpdateUseCase,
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
) -> DocUpdateResult:
    return await world.execute(
        DocUpdateUseCase,
        DocUpdateArgs(
            ref_id=ref_id,
            name=(
                UpdateAction.change_to(DocName(name))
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


async def test_a_doc_is_renamed_where_it_is(world: World) -> None:
    """Its directory stays."""
    recipes, _, pancakes, _ = await a_tree(world)

    result = await _update(world, pancakes.ref_id, name="Crepes")

    assert str(result.updated_doc.name) == "Crepes"
    assert result.updated_doc.parent_dir_ref_id == recipes.ref_id


async def test_a_doc_moved_takes_the_rights_of_where_it_goes(world: World) -> None:
    """And drops those of where it was."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, _, pancakes, _ = await a_tree(world)
    notes = await a_dir(world, (await the_root_dir(world)).ref_id, "Notes")
    await invite(world, dir_link(recipes), bob)
    await invite(world, dir_link(notes), carol)

    result = await _update(world, pancakes.ref_id, parent=notes.ref_id)

    assert result.updated_doc.parent_dir_ref_id == notes.ref_id
    assert await status_of(world, doc_link(pancakes), bob) is None
    carols = await status_of(world, doc_link(pancakes), carol)
    assert carols is not None
    assert carols.access_level == AccessLevel.READER


async def test_a_writer_moves_it_only_where_they_can_write(world: World) -> None:
    """Within the owner's docs; not into their own, nor where they only read."""
    bob = await another_user(world)
    recipes, cakes, pancakes, _ = await a_tree(world)
    archive = await a_dir(world, (await the_root_dir(world)).ref_id, "Archive")
    await invite(world, dir_link(recipes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(archive), bob)
    bobs_root = await the_root_dir(world, await workspace_of(world, bob))

    renamed = await _update(world, pancakes.ref_id, name="Crepes", as_user=bob)
    assert str(renamed.updated_doc.name) == "Crepes"
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, pancakes.ref_id, parent=archive.ref_id, as_user=bob)
    with pytest.raises(InputValidationError, match="different doc collection"):
        await _update(world, pancakes.ref_id, parent=bobs_root.ref_id, as_user=bob)
    moved = await _update(world, pancakes.ref_id, parent=cakes.ref_id, as_user=bob)
    assert moved.updated_doc.parent_dir_ref_id == cakes.ref_id
