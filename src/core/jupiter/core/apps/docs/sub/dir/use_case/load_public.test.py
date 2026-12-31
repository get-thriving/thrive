"""Tests for loading a published directory, as anyone."""

import pytest
from jupiter.core.apps.docs.sub.dir.use_case.archive import (
    DirArchiveArgs,
    DirArchiveUseCase,
)
from jupiter.core.apps.docs.sub.dir.use_case.load_public import (
    DirLoadPublicArgs,
    DirLoadPublicUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_directory_is_loaded_by_anyone(world: World) -> None:
    """With what is in it, but not where it is, its publishing or anyone's access."""
    _, cakes, _, sponge = await a_tree(world)
    published = await publish_entity(world, dir_link(cakes), activate=True)

    result = await world.execute(
        DirLoadPublicUseCase,
        DirLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.dir.ref_id == cakes.ref_id
    assert [entry.doc.ref_id for entry in result.entries] == [sponge.ref_id]
    assert result.parent_dir is None
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    recipes, *_ = await a_tree(world)
    draft = await publish_entity(world, dir_link(recipes))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            DirLoadPublicUseCase,
            DirLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_an_archived_directory_is_not_loaded(world: World) -> None:
    """Archiving it takes it from the public."""
    recipes, *_ = await a_tree(world)
    published = await publish_entity(world, dir_link(recipes), activate=True)
    await world.execute(DirArchiveUseCase, DirArchiveArgs(ref_id=recipes.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            DirLoadPublicUseCase,
            DirLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
