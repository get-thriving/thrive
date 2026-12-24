"""Tests for finding the docs and directories shared with one."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.archive import (
    DocArchiveArgs,
    DocArchiveUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, doc_link
from jupiter.core.apps.docs.use_case.find_shared import (
    DocsFindSharedArgs,
    DocsFindSharedResult,
    DocsFindSharedUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find_shared(
    world: World, *, allow_archived: bool = False, as_user: EntityId | None = None
) -> DocsFindSharedResult:
    return await world.execute(
        DocsFindSharedUseCase,
        DocsFindSharedArgs(allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_what_was_shared_directly_is_found_not_what_it_holds(
    world: World,
) -> None:
    """The way in to a shared tree, with whose it is and the access given."""
    bob = await another_user(world)
    recipes, _, pancakes, sponge = await a_tree(world)
    await dress_up(world, dir_link(recipes), contact=False, location=False, note=False)
    await invite(world, dir_link(recipes), bob)
    await invite(world, doc_link(sponge), bob, level=AccessLevel.WRITER)

    result = await _find_shared(world, as_user=bob)

    assert [entry.dir.ref_id for entry in result.dirs] == [recipes.ref_id]
    assert [str(tag.name) for tag in result.dirs[0].tags] == ["home"]
    assert result.dirs[0].owner.ref_id == world.user_ref_id
    assert result.dirs[0].access_status.access_level == AccessLevel.READER
    assert [entry.doc.ref_id for entry in result.docs] == [sponge.ref_id]
    assert result.docs[0].note is not None
    assert result.docs[0].access_status.access_level == AccessLevel.WRITER
    assert pancakes.ref_id not in [entry.doc.ref_id for entry in result.docs]


async def test_a_directory_shared_alone_comes_with_no_docs(world: World) -> None:
    """None of its own."""
    bob = await another_user(world)
    recipes, _, _, _ = await a_tree(world)
    await invite(world, dir_link(recipes), bob)

    result = await _find_shared(world, as_user=bob)

    assert [entry.dir.ref_id for entry in result.dirs] == [recipes.ref_id]
    assert result.docs == []


async def test_ones_own_docs_are_not_shared_with_them(world: World) -> None:
    """Nor anything when nothing was shared."""
    await a_tree(world)

    result = await _find_shared(world)

    assert result.dirs == []
    assert result.docs == []


async def test_archived_shared_docs_are_found_when_asked(world: World) -> None:
    """Only then."""
    bob = await another_user(world)
    _, _, pancakes, _ = await a_tree(world)
    await invite(world, doc_link(pancakes), bob)
    await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))

    assert (await _find_shared(world, as_user=bob)).docs == []
    archived = await _find_shared(world, allow_archived=True, as_user=bob)
    assert [entry.doc.ref_id for entry in archived.docs] == [pancakes.ref_id]


async def test_docs_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.DOCS, False)

    with pytest.raises(UnavailableForContextError):
        await _find_shared(world)
