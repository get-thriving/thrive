"""Tests for removing a doc."""

import pytest
from jupiter.core.apps.docs.sub.doc.use_case.remove import (
    DocRemoveArgs,
    DocRemoveUseCase,
)
from jupiter.core.apps.docs.testing.builders import (
    a_doc,
    a_tree,
    dir_link,
    doc_link,
    load_doc,
    note_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_doc_is_removed_with_its_note(world: World) -> None:
    """The others in its directory stay."""
    _, _, pancakes, sponge = await a_tree(world)

    await world.execute(DocRemoveUseCase, DocRemoveArgs(ref_id=pancakes.ref_id))

    assert await load_doc(world, pancakes) is None
    assert await note_of(world, pancakes) is None
    assert await load_doc(world, sponge) is not None


async def test_a_writer_of_its_directory_removes_it(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, _, pancakes, _ = await a_tree(world)
    await invite(world, dir_link(recipes), bob, level=AccessLevel.WRITER)
    await invite(world, dir_link(recipes), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            DocRemoveUseCase, DocRemoveArgs(ref_id=pancakes.ref_id), as_user=carol
        )
    await world.execute(
        DocRemoveUseCase, DocRemoveArgs(ref_id=pancakes.ref_id), as_user=bob
    )

    assert await load_doc(world, pancakes) is None


async def test_who_could_read_a_removed_doc_cannot_read_the_next_one(
    world: World,
) -> None:
    """It does not get the removed one's id, nor the access to it."""
    bob = await another_user(world)
    recipes, _, pancakes, _ = await a_tree(world)
    await invite(world, doc_link(pancakes), bob)
    await world.execute(DocRemoveUseCase, DocRemoveArgs(ref_id=pancakes.ref_id))

    crepes = await a_doc(world, recipes.ref_id, "Crepes")

    assert crepes.ref_id != pancakes.ref_id
