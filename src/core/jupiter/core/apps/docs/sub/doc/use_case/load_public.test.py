"""Tests for loading a published doc, as anyone."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.archive import (
    DocArchiveArgs,
    DocArchiveUseCase,
)
from jupiter.core.apps.docs.sub.doc.use_case.load_public import (
    DocLoadPublicArgs,
    DocLoadPublicUseCase,
)
from jupiter.core.apps.docs.testing.builders import (
    a_doc,
    a_tree,
    dir_link,
    doc_link,
    the_root_dir,
)
from jupiter.core.common.sub.access.testing.builders import workspace_of
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_doc_is_loaded_by_anyone(world: World) -> None:
    """With its note, but not its publishing or anyone's access."""
    _, _, pancakes, _ = await a_tree(world)
    published = await publish_entity(world, doc_link(pancakes), activate=True)

    result = await world.execute(
        DocLoadPublicUseCase,
        DocLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.doc.ref_id == pancakes.ref_id
    assert result.note.owner.ref_id == pancakes.ref_id
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_draft_or_a_published_directory_is_not_loaded_as_a_doc(
    world: World,
) -> None:
    """Only a live doc."""
    recipes, _, pancakes, _ = await a_tree(world)
    draft = await publish_entity(world, doc_link(pancakes))
    a_directory = await publish_entity(world, dir_link(recipes), activate=True)

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            DocLoadPublicUseCase,
            DocLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )
    with pytest.raises(InputValidationError, match="not refer to a doc"):
        await world.execute(
            DocLoadPublicUseCase,
            DocLoadPublicArgs(external_id=a_directory.external_id),
            as_user=AS_GUEST,
        )


async def test_an_archived_doc_is_not_loaded(world: World) -> None:
    """Archiving it takes it from the public."""
    _, _, pancakes, _ = await a_tree(world)
    published = await publish_entity(world, doc_link(pancakes), activate=True)
    await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            DocLoadPublicUseCase,
            DocLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        root = await the_root_dir(world, await workspace_of(world, u))
        return doc_link(await a_doc(world, root.ref_id, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            DocLoadPublicUseCase,
            DocLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
