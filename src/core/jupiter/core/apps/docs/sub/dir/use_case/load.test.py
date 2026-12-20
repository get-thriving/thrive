"""Tests for loading a directory."""

import pytest
from jupiter.core.apps.docs.sub.dir.use_case.archive import (
    DirArchiveArgs,
    DirArchiveUseCase,
)
from jupiter.core.apps.docs.sub.dir.use_case.load import DirLoadArgs, DirLoadUseCase
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


def _args(
    ref_id: EntityId,
    allow_archived: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
) -> DirLoadArgs:
    return DirLoadArgs(
        ref_id=ref_id, allow_archived=allow_archived, filter_ref_ids=filter_ref_ids
    )


async def test_a_directory_is_loaded_with_what_is_in_it(world: World) -> None:
    """Its docs and directories, some docs when asked."""
    recipes, cakes, pancakes, _ = await a_tree(world)

    result = await world.execute(DirLoadUseCase, _args(recipes.ref_id))
    none_of_the_docs = await world.execute(
        DirLoadUseCase, _args(recipes.ref_id, filter_ref_ids=[cakes.ref_id])
    )

    assert [entry.doc.ref_id for entry in result.entries] == [pancakes.ref_id]
    assert [entry.dir.ref_id for entry in result.subdirs] == [cakes.ref_id]
    assert result.access_status is not None
    assert none_of_the_docs.entries == []


async def test_an_archived_directory_is_loaded_only_when_asked(world: World) -> None:
    """With what was archived with it."""
    recipes, *_ = await a_tree(world)
    await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(DirLoadUseCase, _args(recipes.ref_id))
    result = await world.execute(
        DirLoadUseCase, _args(recipes.ref_id, allow_archived=True)
    )

    assert result.dir.archived
    assert [entry.doc.archived for entry in result.entries] == [True]


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is, not the directory it is in."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, *_ = await a_tree(world)
    await invite(world, dir_link(recipes), bob)

    result = await world.execute(DirLoadUseCase, _args(recipes.ref_id), as_user=bob)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    assert result.parent_dir is None
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(DirLoadUseCase, _args(recipes.ref_id), as_user=carol)


async def test_docs_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    recipes, *_ = await a_tree(world)
    await world.set_workspace_feature(WorkspaceFeature.DOCS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(DirLoadUseCase, _args(recipes.ref_id))
