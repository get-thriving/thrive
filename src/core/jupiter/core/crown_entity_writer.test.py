"""Tests for the writer that makes crown entities and grants access to them."""

from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.crown_entity_writer import AclCrownEntityWriter, CrownEntityWriter
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def test_a_created_entity_is_granted_to_its_maker(world: World) -> None:
    """At the level asked for, owner by default."""
    writer: CrownEntityWriter = AclCrownEntityWriter(concept_registry())
    async with world.uow() as uow:
        collection = await uow.get_for(SmartListCollection).load_by_parent(
            world.workspace_ref_id
        )
        created = await writer.create_entity(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            world.user_ref_id,
            SmartList.new_smart_list(
                world.domain_context(), collection.ref_id, SmartListName("Films"), None
            ),
        )

    status = await status_of(world, link_to(created), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_created_entity_inherits_what_its_parent_is_shared_with(
    world: World,
) -> None:
    """Besides the access its maker gets."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    smart_list = await a_smart_list(world)
    await invite(world, link_to(smart_list), bob, level=AccessLevel.WRITER)
    await invite(world, link_to(smart_list), cat)

    async with world.uow() as uow:
        created = await AclCrownEntityWriter(concept_registry()).create_entity(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            bob,
            SmartListItem.new_smart_list_item(
                world.domain_context(),
                smart_list.ref_id,
                SmartListItemName("Dune"),
                False,
                None,
            ),
            AccessLevel.WRITER,
        )

    bobs = await status_of(world, link_to(created), bob)
    cats = await status_of(world, link_to(created), cat)
    assert bobs is not None
    assert (bobs.access_level, bobs.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
    assert cats is not None
    assert (cats.access_level, cats.reason) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
    )


async def test_what_a_collaborator_makes_is_owned_by_the_owner_of_where_it_is(
    world: World,
) -> None:
    """The maker keeps the access the shared entity gives them, and no more."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await invite(world, link_to(smart_list), bob, level=AccessLevel.WRITER)

    async with world.uow() as uow:
        created = await AclCrownEntityWriter(concept_registry()).create_entity(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            bob,
            SmartListItem.new_smart_list_item(
                world.domain_context(),
                smart_list.ref_id,
                SmartListItemName("Dune"),
                False,
                None,
            ),
        )

    anns = await status_of(world, link_to(created), world.user_ref_id)
    bobs = await status_of(world, link_to(created), bob)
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


async def test_what_the_owner_makes_in_their_own_entity_is_theirs(
    world: World,
) -> None:
    """Whoever else it is shared with."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await invite(world, link_to(smart_list), bob, level=AccessLevel.WRITER)

    item = await a_smart_list_item(world, smart_list.ref_id)

    anns = await status_of(world, link_to(item), world.user_ref_id)
    bobs = await status_of(world, link_to(item), bob)
    assert anns is not None
    assert anns.access_level == AccessLevel.OWNER
    assert bobs is not None
    assert bobs.access_level == AccessLevel.WRITER


async def test_a_support_entity_is_granted_nothing(world: World) -> None:
    """It goes with what it is about."""
    task = await a_todo_task(world)

    async with world.uow() as uow:
        await AclCrownEntityWriter(concept_registry()).grant_access_after_create(
            world.domain_context(), uow, world.user_ref_id, task, AccessLevel.OWNER
        )

    assert await status_of(world, link_to(task), world.user_ref_id) is None
