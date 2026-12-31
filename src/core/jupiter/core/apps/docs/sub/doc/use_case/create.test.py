"""Tests for making a doc in a directory."""

from dataclasses import replace

from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.use_case.create import (
    DocCreateArgs,
    DocCreateUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_dir, a_doc, the_root_dir
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.common.sub.notes.testing.builders import paragraph
from jupiter.core.testing.world import World


async def test_a_doc_is_made_in_a_directory(world: World) -> None:
    """And its maker owns it."""
    root = await the_root_dir(world)

    doc = await a_doc(world, root.ref_id)

    assert doc.parent_dir_ref_id == root.ref_id
    status = await status_of(world, link_to(doc), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_what_a_writer_makes_in_a_shared_directory_is_the_owners(
    world: World,
) -> None:
    """The writer can still change it."""
    bob = await another_user(world)
    recipes = await a_dir(world, (await the_root_dir(world)).ref_id)
    await invite(world, link_to(recipes), bob, level=AccessLevel.WRITER)

    doc = await a_doc(world, recipes.ref_id, as_user=bob)

    anns = await status_of(world, link_to(doc), world.user_ref_id)
    bobs = await status_of(world, link_to(doc), bob)
    assert anns is not None
    assert (anns.access_level, anns.reason) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )
    assert bobs is not None
    assert (bobs.access_level, bobs.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )


async def test_a_doc_sent_again_is_the_same_doc_with_the_new_text(
    world: World,
) -> None:
    """A client that retries does not make two."""
    root = await the_root_dir(world)
    args = DocCreateArgs(
        idempotency_key=DocIdempotencyKey("pancakes-once"),
        name=DocName("Pancakes"),
        content=[],
        parent_dir_ref_id=root.ref_id,
    )

    first = await world.execute(DocCreateUseCase, args)
    again = await world.execute(
        DocCreateUseCase, replace(args, content=[paragraph("Eggs")])
    )

    assert again.new_doc.ref_id == first.new_doc.ref_id
    assert again.new_note.ref_id == first.new_note.ref_id
    assert again.new_note.content == [paragraph("Eggs")]
