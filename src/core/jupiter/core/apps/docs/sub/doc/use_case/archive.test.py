"""Tests for archiving a doc."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.archive import (
    DocArchiveArgs,
    DocArchiveUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, load_doc, note_of
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_doc_is_archived_with_its_note(world: World) -> None:
    """The others in its directory stay."""
    _, _, pancakes, sponge = await a_tree(world)

    await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))

    stored = await load_doc(world, pancakes)
    note = await note_of(world, pancakes)
    other = await load_doc(world, sponge)
    assert stored is not None
    assert stored.archived
    assert note is not None
    assert note.archived
    assert other is not None
    assert not other.archived


async def test_a_writer_of_its_directory_archives_it(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, _, pancakes, _ = await a_tree(world)
    await invite(world, dir_link(recipes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(recipes), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id), as_user=carol
        )
    await world.execute(
        DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id), as_user=bob
    )

    stored = await load_doc(world, pancakes)
    assert stored is not None
    assert stored.archived


async def test_docs_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    _, _, pancakes, _ = await a_tree(world)
    await world.set_workspace_feature(WorkspaceFeature.DOCS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))
