"""Tests for the docs of a workspace."""

from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_doc_collection_belongs_to_a_workspace() -> None:
    """One per workspace."""
    collection = DocCollection.new_doc_collection(
        make_domain_context(), workspace_ref_id=EntityId("7")
    )

    assert collection.workspace.ref_id == EntityId("7")
    assert collection.parent_ref_id == EntityId("7")


async def test_a_new_workspace_has_its_docs_with_a_root_directory(
    world: World,
) -> None:
    """And nothing else."""
    async with world.uow() as uow:
        collection = await uow.get_for(DocCollection).load_by_parent(
            world.workspace_ref_id
        )
        dirs = await uow.get_for(Dir).find_all(collection.ref_id)

    [root] = dirs
    assert root.is_root
