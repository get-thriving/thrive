"""Tests for loading a doc."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.archive import (
    DocArchiveArgs,
    DocArchiveUseCase,
)
from jupiter.core.apps.docs.sub.doc.use_case.load import DocLoadArgs, DocLoadUseCase
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, doc_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_doc_is_loaded_with_all_that_hangs_off_it(world: World) -> None:
    """Its note, tags, location and publishing."""
    _, _, pancakes, _ = await a_tree(world)
    await dress_up(world, doc_link(pancakes), contact=False, note=False)
    published = await publish_entity(world, doc_link(pancakes))

    result = await world.execute(
        DocLoadUseCase, DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=False)
    )

    assert result.doc.ref_id == pancakes.ref_id
    assert result.note.owner.ref_id == pancakes.ref_id
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.location is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_doc_is_loaded_only_when_asked(world: World) -> None:
    """With its archived note."""
    _, _, pancakes, _ = await a_tree(world)
    await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            DocLoadUseCase, DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=False)
        )
    result = await world.execute(
        DocLoadUseCase, DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=True)
    )

    assert result.doc.archived
    assert result.note.archived


async def test_a_reader_of_its_directory_loads_it_but_a_stranger_cannot(
    world: World,
) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, _, pancakes, _ = await a_tree(world)
    await invite(world, dir_link(recipes), bob)

    result = await world.execute(
        DocLoadUseCase,
        DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=False),
        as_user=bob,
    )

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            DocLoadUseCase,
            DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=False),
            as_user=carol,
        )


async def test_docs_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    _, _, pancakes, _ = await a_tree(world)
    await world.set_workspace_feature(WorkspaceFeature.DOCS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            DocLoadUseCase, DocLoadArgs(ref_id=pancakes.ref_id, allow_archived=False)
        )
