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
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def the_root_dir(world: World) -> Dir:
    """The directory every other one of the world's workspace is in."""
    async with world.uow() as uow:
        collection = await uow.get_for(DocCollection).load_by_parent(
            world.workspace_ref_id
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
