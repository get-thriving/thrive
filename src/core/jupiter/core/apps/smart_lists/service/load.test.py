"""Tests for loading a smart list with what hangs off it."""

from jupiter.core.apps.smart_lists.service.load import SmartListLoadService
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def test_a_bare_smart_list_is_loaded(world: World) -> None:
    """With nothing hanging off it, nor an access status when no one asks."""
    smart_list = await a_smart_list(world)

    async with world.uow() as uow:
        result = await SmartListLoadService().do_it(
            uow, world.workspace_ref_id, smart_list
        )

    assert result.smart_list == smart_list
    assert (result.tags, result.smart_list_items) == ([], [])
    assert result.note is None
    assert result.publish_entity is None
    assert result.smart_list_item_generic_tags is None
    assert result.smart_list_item_contacts is None
    assert result.smart_list_item_notes is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_smart_list_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its tags, note, publishing, items and the asker's access."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_link(smart_list), contact=False, location=False)
    published = await publish_entity(world, smart_list_link(smart_list))

    async with world.uow() as uow:
        result = await SmartListLoadService().do_it(
            uow, world.workspace_ref_id, smart_list, user_ref_id=world.user_ref_id
        )
        unpublished = await SmartListLoadService().do_it(
            uow, world.workspace_ref_id, smart_list, include_publish_entity=False
        )

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert [it.ref_id for it in result.smart_list_items] == [item.ref_id]
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert unpublished.publish_entity is None


async def test_the_items_tags_contacts_and_notes_come_when_asked_for(
    world: World,
) -> None:
    """For each item that has them."""
    smart_list = await a_smart_list(world)
    dressed = await a_smart_list_item(world, smart_list.ref_id, "Dressed")
    bare = await a_smart_list_item(world, smart_list.ref_id, "Bare")
    await dress_up(world, smart_list_item_link(dressed))

    async with world.uow() as uow:
        result = await SmartListLoadService().do_it(
            uow,
            world.workspace_ref_id,
            smart_list,
            include_item_tags_and_notes=True,
        )

    assert result.smart_list_item_generic_tags is not None
    assert result.smart_list_item_contacts is not None
    assert result.smart_list_item_notes is not None
    tags = result.smart_list_item_generic_tags
    assert [str(tag.name) for tag in tags[dressed.ref_id]] == ["home"]
    assert bare.ref_id not in tags
    contacts = result.smart_list_item_contacts
    assert [str(contact.name) for contact in contacts[dressed.ref_id]] == ["Grace"]
    assert [note.owner.ref_id for note in result.smart_list_item_notes] == [
        dressed.ref_id
    ]


async def test_archived_items_come_only_when_asked_for(world: World) -> None:
    """Otherwise only the live ones."""
    smart_list = await a_smart_list(world)
    gone = await a_smart_list_item(world, smart_list.ref_id, "Gone")
    kept = await a_smart_list_item(world, smart_list.ref_id, "Kept")
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=gone.ref_id)
    )

    async with world.uow() as uow:
        live = await SmartListLoadService().do_it(
            uow, world.workspace_ref_id, smart_list, user_ref_id=world.user_ref_id
        )
        every = await SmartListLoadService().do_it(
            uow,
            world.workspace_ref_id,
            smart_list,
            user_ref_id=world.user_ref_id,
            allow_archived_items=True,
        )

    assert [it.ref_id for it in live.smart_list_items] == [kept.ref_id]
    assert {it.ref_id for it in every.smart_list_items} == {gone.ref_id, kept.ref_id}
