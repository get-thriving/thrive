"""Builders for directories and docs, in a `World`."""

from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.sub.dir.name import DirName
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.use_case.create import (
    DirCreateArgs,
    DirCreateUseCase,
)
from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.apps.docs.sub.doc.use_case.create import (
    DocCreateArgs,
    DocCreateUseCase,
)
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def the_root_dir(world: World, workspace_ref_id: EntityId | None = None) -> Dir:
    """The directory every other one of a workspace is in, the world's by default."""
    async with world.uow() as uow:
        collection = await uow.get_for(DocCollection).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )
        dirs = await uow.get_for(Dir).find_all_generic(
            parent_ref_id=collection.ref_id, allow_archived=False
        )
    (root,) = [the_dir for the_dir in dirs if the_dir.parent_dir_ref_id is None]
    return root


async def a_dir(
    world: World,
    parent_dir_ref_id: EntityId,
    name: str = "Recipes",
    *,
    as_user: EntityId | None = None,
) -> Dir:
    """A new directory in another."""
    result = await world.execute(
        DirCreateUseCase,
        DirCreateArgs(name=DirName(name), parent_dir_ref_id=parent_dir_ref_id),
        as_user=as_user,
    )
    return result.new_dir


async def a_doc(
    world: World,
    parent_dir_ref_id: EntityId,
    name: str = "Pancakes",
    *,
    as_user: EntityId | None = None,
) -> Doc:
    """A new, empty doc in a directory."""
    result = await world.execute(
        DocCreateUseCase,
        DocCreateArgs(
            idempotency_key=DocIdempotencyKey(f"{name}-{parent_dir_ref_id}"),
            name=DocName(name),
            content=[],
            parent_dir_ref_id=parent_dir_ref_id,
        ),
        as_user=as_user,
    )
    return result.new_doc


def dir_link(the_dir: Dir) -> EntityLink:
    """The link to a directory, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.DIR.value, the_dir.ref_id)


def doc_link(doc: Doc) -> EntityLink:
    """The link to a doc, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.DOC.value, doc.ref_id)


async def a_tree(world: World) -> tuple[Dir, Dir, Doc, Doc]:
    """Recipes, with the doc Pancakes and the directory Cakes, with Sponge in it."""
    root = await the_root_dir(world)
    recipes = await a_dir(world, root.ref_id, "Recipes")
    cakes = await a_dir(world, recipes.ref_id, "Cakes")
    pancakes = await a_doc(world, recipes.ref_id, "Pancakes")
    sponge = await a_doc(world, cakes.ref_id, "Sponge")
    return recipes, cakes, pancakes, sponge


async def load_dir(world: World, the_dir: Dir) -> Dir | None:
    """A directory as it is stored now, archived or not, if it is still there."""
    async with world.uow() as uow:
        return await uow.get_for(Dir).load_optional_by_id(
            the_dir.ref_id, allow_archived=True
        )


async def load_doc(world: World, doc: Doc) -> Doc | None:
    """A doc as it is stored now, archived or not, if it is still there."""
    async with world.uow() as uow:
        return await uow.get_for(Doc).load_optional_by_id(
            doc.ref_id, allow_archived=True
        )


async def note_of(world: World, doc: Doc) -> Note | None:
    """The note a doc's content is kept in, archived or not."""
    async with world.uow() as uow:
        notes = await uow.get_for(Note).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=doc_link(doc)
        )
    return notes[0] if notes else None
