"""Tests for archiving a directory."""

import pytest
from jupiter.core.apps.docs.sub.dir.use_case.archive import (
    DirArchiveArgs,
    DirArchiveUseCase,
)
from jupiter.core.apps.docs.testing.builders import (
    a_tree,
    dir_link,
    load_dir,
    load_doc,
    the_root_dir,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_directory_is_archived_with_all_in_it(world: World) -> None:
    """Its directories and docs."""
    recipes, cakes, pancakes, sponge = await a_tree(world)

    await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id))

    for the_dir in (recipes, cakes):
        stored = await load_dir(world, the_dir)
        assert stored is not None
        assert stored.archived
    for doc in (pancakes, sponge):
        stored_doc = await load_doc(world, doc)
        assert stored_doc is not None
        assert stored_doc.archived


async def test_the_root_directory_is_refused(world: World) -> None:
    """Everything is in it."""
    root = await the_root_dir(world)

    with pytest.raises(InputValidationError, match="root directory"):
        await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=root.ref_id))


async def test_a_writer_archives_a_shared_directory(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, *_ = await a_tree(world)
    await invite(world, dir_link(recipes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(recipes), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id), as_user=carol
        )
    await world.execute(
        DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id), as_user=bob
    )

    stored = await load_dir(world, recipes)
    assert stored is not None
    assert stored.archived


async def test_docs_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    recipes, *_ = await a_tree(world)
    await world.set_workspace_feature(WorkspaceFeature.DOCS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id))
