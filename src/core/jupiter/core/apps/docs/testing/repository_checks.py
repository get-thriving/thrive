"""What the doc and directory repositories do, on each backend. See ADR 0027."""

from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.sub.dir.root import Dir, DirRepository
from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.root import Doc, DocRepository
from jupiter.core.apps.docs.testing.builders import a_tree, the_root_dir
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World


async def repositories_are(world: World, docs: type, dirs: type) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(Doc), docs)
        assert isinstance(uow.get_for(Dir), dirs)


async def the_root_dir_is_the_one_without_a_parent(world: World) -> None:
    """Whatever other directories there are."""
    recipes, *_ = await a_tree(world)

    async with world.uow() as uow:
        root = await uow.get(DirRepository).load_root_dir(recipes.doc_collection.ref_id)

    assert root.parent_dir_ref_id is None
    assert root.ref_id == recipes.parent_dir_ref_id


async def docs_are_found_by_their_directory(world: World) -> None:
    """Archived ones only when asked."""
    recipes, cakes, pancakes, sponge = await a_tree(world)
    async with world.uow() as uow:
        await uow.get_for(Doc).save(
            sponge.mark_archived(make_domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        repository = uow.get(DocRepository)
        in_recipes = await repository.find_all_for_parent_dir(
            doc_collection_ref_id=recipes.doc_collection.ref_id,
            parent_dir_ref_id=recipes.ref_id,
            allow_archived=False,
        )
        in_cakes = await repository.find_all_for_parent_dir(
            doc_collection_ref_id=recipes.doc_collection.ref_id,
            parent_dir_ref_id=cakes.ref_id,
            allow_archived=False,
        )
        in_cakes_archived_too = await repository.find_all_for_parent_dir(
            doc_collection_ref_id=recipes.doc_collection.ref_id,
            parent_dir_ref_id=cakes.ref_id,
            allow_archived=True,
        )

    assert [doc.ref_id for doc in in_recipes] == [pancakes.ref_id]
    assert in_cakes == []
    assert [doc.ref_id for doc in in_cakes_archived_too] == [sponge.ref_id]


async def a_doc_is_made_once_per_idempotency_key(world: World) -> None:
    """Asking again gives back the one made the first time."""
    root = await the_root_dir(world)
    async with world.uow() as uow:
        collection = await uow.get_for(DocCollection).load_by_parent(
            world.workspace_ref_id
        )

    def _doc(name: str) -> Doc:
        return Doc.new_doc(
            make_domain_context(),
            doc_collection_ref_id=collection.ref_id,
            parent_dir_ref_id=root.ref_id,
            idempotency_key=DocIdempotencyKey("pancakes-1"),
            name=DocName(name),
        )

    async with world.uow() as uow:
        first, first_made = await uow.get(DocRepository).create_if_not_exists(
            _doc("Pancakes")
        )
    async with world.uow() as uow:
        again, again_made = await uow.get(DocRepository).create_if_not_exists(
            _doc("Crepes")
        )

    assert first_made
    assert not again_made
    assert again.ref_id == first.ref_id
    assert str(again.name) == "Pancakes"
