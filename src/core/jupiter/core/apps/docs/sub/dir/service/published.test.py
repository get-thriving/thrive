"""Tests for what of a published directory a guest can reach."""

import pytest
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.service.published import (
    DirPublishedLoadService,
    PublishedDirContext,
)
from jupiter.core.apps.docs.testing.builders import (
    a_dir,
    a_doc,
    a_tree,
    dir_link,
    doc_link,
    the_root_dir,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _context(world: World, external_id: PublishExternalId) -> PublishedDirContext:
    async with world.uow() as uow:
        return await DirPublishedLoadService().load_context(uow, external_id)


async def test_a_live_published_directory_is_found(world: World) -> None:
    """With the docs of its workspace."""
    recipes, *_ = await a_tree(world)
    published = await publish_entity(world, dir_link(recipes), activate=True)

    context = await _context(world, published.external_id)

    assert context.published_dir.ref_id == recipes.ref_id
    assert context.publish_entity.ref_id == published.ref_id
    assert context.doc_collection.ref_id == recipes.doc_collection.ref_id


async def test_a_draft_or_something_else_is_not_found(world: World) -> None:
    """Only a live directory."""
    recipes, _, pancakes, _ = await a_tree(world)
    draft = await publish_entity(world, dir_link(recipes))
    a_doc_published = await publish_entity(world, doc_link(pancakes), activate=True)

    with pytest.raises(InputValidationError, match="not active"):
        await _context(world, draft.external_id)
    with pytest.raises(InputValidationError, match="does not refer to a directory"):
        await _context(world, a_doc_published.external_id)


async def test_a_guest_reaches_the_directories_and_docs_under_it(
    world: World,
) -> None:
    """However deep."""
    recipes, cakes, pancakes, sponge = await a_tree(world)
    birthday = await a_dir(world, cakes.ref_id, "Birthday")
    published = await publish_entity(world, dir_link(recipes), activate=True)
    context = await _context(world, published.external_id)
    service = DirPublishedLoadService()

    async with world.uow() as uow:
        for the_dir in (recipes, cakes, birthday):
            loaded = await service.load_dir_under_published_root(
                uow, context, the_dir.ref_id
            )
            assert loaded.ref_id == the_dir.ref_id
        found_pancakes = await service.load_doc_under_published_dir(
            uow, context, recipes.ref_id, pancakes.ref_id
        )
        found_sponge = await service.load_doc_under_published_dir(
            uow, context, cakes.ref_id, sponge.ref_id
        )

    assert found_pancakes.ref_id == pancakes.ref_id
    assert found_sponge.ref_id == sponge.ref_id


async def test_nothing_outside_it_is_reached(world: World) -> None:
    """Not its parent, a sibling, a doc asked for by the wrong directory, nor Bob's."""
    bob = await another_user(world)
    recipes, cakes, pancakes, sponge = await a_tree(world)
    root = await the_root_dir(world)
    notes = await a_dir(world, root.ref_id, "Notes")
    secret = await a_doc(world, notes.ref_id, "Secret")
    bobs_root = (await the_root_dir(world, await workspace_of(world, bob))).ref_id
    bobs = await a_doc(world, bobs_root, "Bob's", as_user=bob)
    published = await publish_entity(world, dir_link(cakes), activate=True)
    context = await _context(world, published.external_id)
    service = DirPublishedLoadService()

    async with world.uow() as uow:
        for the_dir in (root, recipes, notes):
            with pytest.raises(InputValidationError, match="not part of"):
                await service.load_dir_under_published_root(
                    uow, context, the_dir.ref_id
                )
        with pytest.raises(InputValidationError, match="not part of"):
            await service.load_doc_under_published_dir(
                uow, context, recipes.ref_id, pancakes.ref_id
            )
        with pytest.raises(InputValidationError, match="requested directory"):
            await service.load_doc_under_published_dir(
                uow, context, cakes.ref_id, secret.ref_id
            )
        with pytest.raises(InputValidationError, match="this workspace"):
            await service.load_doc_under_published_dir(
                uow, context, cakes.ref_id, bobs.ref_id
            )
        with pytest.raises(InputValidationError, match="not part of"):
            await service.load_dir_under_published_root(uow, context, bobs_root)
        assert (
            await service.load_doc_under_published_dir(
                uow, context, cakes.ref_id, sponge.ref_id
            )
        ).ref_id == sponge.ref_id


async def test_an_archived_directory_is_not_reached(world: World) -> None:
    """Archiving it takes it from the public."""
    recipes, cakes, *_ = await a_tree(world)
    published = await publish_entity(world, dir_link(recipes), activate=True)
    context = await _context(world, published.external_id)
    async with world.uow() as uow:
        await uow.get_for(Dir).save(
            cakes.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await DirPublishedLoadService().load_dir_under_published_root(
                uow, context, cakes.ref_id
            )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        root = await the_root_dir(world, await workspace_of(world, u))
        return dir_link(await a_dir(world, root.ref_id, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _context(world, published.external_id)
