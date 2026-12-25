"""Tests for loading a directory with what is right inside it."""

from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.dir.service.load import DirLoadResult, DirLoadService
from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.apps.docs.testing.builders import (
    a_dir,
    a_doc,
    a_tree,
    dir_link,
    doc_link,
    the_root_dir,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.crown_entity_reader import (
    AclCrownEntityReader,
    UnrestrictedCrownEntityReader,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World,
    the_dir: Dir,
    *,
    user_ref_id: EntityId | None = None,
    allow_archived: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    include_publish_entity: bool = True,
) -> DirLoadResult:
    async with world.uow() as uow:
        return await DirLoadService().do_it(
            uow,
            world.workspace_ref_id,
            the_dir,
            crown_entity_reader=(
                AclCrownEntityReader(uow, user_ref_id)
                if user_ref_id is not None
                else UnrestrictedCrownEntityReader(uow)
            ),
            user_ref_id=user_ref_id,
            allow_archived=allow_archived,
            filter_ref_ids=filter_ref_ids,
            include_publish_entity=include_publish_entity,
        )


async def test_a_directory_comes_with_its_docs_and_directories(
    world: World,
) -> None:
    """Only those right in it, the directories by name, with tags, notes and owners."""
    recipes, cakes, pancakes, _ = await a_tree(world)
    breads = await a_dir(world, recipes.ref_id, "Breads")
    await dress_up(world, dir_link(cakes), contact=False, location=False, note=False)
    await dress_up(world, doc_link(pancakes), contact=False, location=False, note=False)
    await dress_up(
        world,
        dir_link(recipes),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )

    result = await _load(world, recipes, user_ref_id=world.user_ref_id)

    assert result.dir.ref_id == recipes.ref_id
    assert [entry.dir.ref_id for entry in result.subdirs] == [
        breads.ref_id,
        cakes.ref_id,
    ]
    assert [str(tag.name) for tag in result.subdirs[1].tags] == ["home"]
    [entry] = result.entries
    assert entry.doc.ref_id == pancakes.ref_id
    assert entry.note.owner == doc_link(pancakes)
    assert [str(tag.name) for tag in entry.tags] == ["home"]
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status is not None
    assert result.publish_entity is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert result.parent_dir == await the_root_dir(world)
    assert result.parent_dir_access_status is not None


async def test_some_docs_or_archived_ones_come_when_asked(world: World) -> None:
    """And no publishing nor access for a guest."""
    recipes, _, pancakes, _ = await a_tree(world)
    crepes = await a_doc(world, recipes.ref_id, "Crepes")
    async with world.uow() as uow:
        await uow.get_for(Doc).save(
            crepes.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    live = await _load(world, recipes, include_publish_entity=False)
    everything = await _load(world, recipes, allow_archived=True)
    some = await _load(
        world, recipes, filter_ref_ids=[crepes.ref_id], allow_archived=True
    )

    assert [entry.doc.ref_id for entry in live.entries] == [pancakes.ref_id]
    assert len(everything.entries) == 2
    assert [entry.doc.ref_id for entry in some.entries] == [crepes.ref_id]
    assert live.publish_entity is None
    assert live.access_status is None
    assert live.entries[0].access_status is None


async def test_only_who_can_read_the_parent_is_told_of_it(world: World) -> None:
    """Bob, who can read Cakes alone, does not learn of Recipes; nor does a guest."""
    bob = await another_user(world)
    recipes, cakes, _, sponge = await a_tree(world)
    await invite(world, dir_link(cakes), bob)

    for_bob = await _load(world, cakes, user_ref_id=bob)
    for_a_guest = await _load(world, cakes)
    for_ada = await _load(world, cakes, user_ref_id=world.user_ref_id)

    assert for_bob.parent_dir is None
    assert for_bob.parent_dir_access_status is None
    assert [entry.doc.ref_id for entry in for_bob.entries] == [sponge.ref_id]
    assert for_a_guest.parent_dir is None
    assert for_ada.parent_dir is not None
    assert for_ada.parent_dir.ref_id == recipes.ref_id


async def test_the_root_directory_has_no_parent(world: World) -> None:
    """It is the top of the tree."""
    result = await _load(
        world, await the_root_dir(world), user_ref_id=world.user_ref_id
    )

    assert result.parent_dir is None
    assert result.parent_dir_access_status is None
