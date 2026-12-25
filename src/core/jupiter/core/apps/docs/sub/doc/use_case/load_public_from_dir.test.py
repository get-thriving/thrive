"""Tests for loading a doc inside a published directory, as anyone."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.load_public_from_dir import (
    DocLoadPublicFromDirArgs,
    DocLoadPublicFromDirUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError


async def test_a_doc_deep_in_a_published_directory_is_loaded(world: World) -> None:
    """With its note, but not its publishing or anyone's access."""
    recipes, cakes, _, sponge = await a_tree(world)
    published = await publish_entity(world, dir_link(recipes), activate=True)

    result = await world.execute(
        DocLoadPublicFromDirUseCase,
        DocLoadPublicFromDirArgs(
            external_id=published.external_id,
            dir_ref_id=cakes.ref_id,
            ref_id=sponge.ref_id,
        ),
        as_user=AS_GUEST,
    )

    assert result.doc.ref_id == sponge.ref_id
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_doc_outside_it_or_in_another_directory_is_refused(
    world: World,
) -> None:
    """Even when the directory asked for is inside it."""
    recipes, cakes, pancakes, _ = await a_tree(world)
    published = await publish_entity(world, dir_link(cakes), activate=True)

    with pytest.raises(InputValidationError, match="not part of"):
        await world.execute(
            DocLoadPublicFromDirUseCase,
            DocLoadPublicFromDirArgs(
                external_id=published.external_id,
                dir_ref_id=recipes.ref_id,
                ref_id=pancakes.ref_id,
            ),
            as_user=AS_GUEST,
        )
    with pytest.raises(InputValidationError, match="requested directory"):
        await world.execute(
            DocLoadPublicFromDirUseCase,
            DocLoadPublicFromDirArgs(
                external_id=published.external_id,
                dir_ref_id=cakes.ref_id,
                ref_id=pancakes.ref_id,
            ),
            as_user=AS_GUEST,
        )
