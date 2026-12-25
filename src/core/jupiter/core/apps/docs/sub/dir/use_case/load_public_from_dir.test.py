"""Tests for loading a directory inside a published one, as anyone."""

import pytest
from jupiter.core.apps.docs.sub.dir.use_case.load_public_from_dir import (
    DirLoadPublicFromDirArgs,
    DirLoadPublicFromDirUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_dir, a_tree, dir_link
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError


async def test_a_directory_inside_a_published_one_is_loaded(world: World) -> None:
    """With what is in it."""
    recipes, cakes, _, sponge = await a_tree(world)
    published = await publish_entity(world, dir_link(recipes), activate=True)

    result = await world.execute(
        DirLoadPublicFromDirUseCase,
        DirLoadPublicFromDirArgs(
            external_id=published.external_id, ref_id=cakes.ref_id
        ),
        as_user=AS_GUEST,
    )

    assert result.dir.ref_id == cakes.ref_id
    assert [entry.doc.ref_id for entry in result.entries] == [sponge.ref_id]
    assert result.publish_entity is None
    assert result.access_status is None


async def test_one_outside_it_is_refused(world: World) -> None:
    """A sibling of the published directory, say."""
    recipes, cakes, *_ = await a_tree(world)
    notes = await a_dir(world, recipes.ref_id, "Notes")
    published = await publish_entity(world, dir_link(cakes), activate=True)

    for outside in (recipes, notes):
        with pytest.raises(InputValidationError, match="not part of"):
            await world.execute(
                DirLoadPublicFromDirUseCase,
                DirLoadPublicFromDirArgs(
                    external_id=published.external_id, ref_id=outside.ref_id
                ),
                as_user=AS_GUEST,
            )
