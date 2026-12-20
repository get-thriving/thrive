"""Tests for loading a smart list."""

from typing import Any

import pytest
from jupiter.core.apps.smart_lists.service.load import SmartListLoadResult
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.apps.smart_lists.use_case.load import (
    SmartListLoadArgs,
    SmartListLoadUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> SmartListLoadResult:
    fields: dict[str, Any] = {
        "ref_id": ref_id,
        "allow_archived": None,
        "allow_archived_items": None,
        "allow_archived_tags": None,
    }
    fields.update(overrides)
    return await world.execute(
        SmartListLoadUseCase, SmartListLoadArgs(**fields), as_user=as_user
    )


async def test_a_smart_list_is_loaded_with_its_items_and_access(
    world: World,
) -> None:
    """And its owner; the items' tags and notes only when asked for."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_item_link(item))

    result = await _load(world, smart_list.ref_id)
    detailed = await _load(world, smart_list.ref_id, include_item_tags_and_notes=True)

    assert result.smart_list == smart_list
    assert [it.ref_id for it in result.smart_list_items] == [item.ref_id]
    assert result.smart_list_item_notes is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert detailed.smart_list_item_notes is not None
    assert len(detailed.smart_list_item_notes) == 1


async def test_an_archived_smart_list_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """With its archived items, when those are asked for too."""
    smart_list = await a_smart_list(world)
    await a_smart_list_item(world, smart_list.ref_id)
    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=smart_list.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, smart_list.ref_id, allow_archived=False)
    bare = await _load(world, smart_list.ref_id, allow_archived=True)
    full = await _load(
        world, smart_list.ref_id, allow_archived=True, allow_archived_items=True
    )
    assert bare.smart_list.archived
    assert bare.smart_list_items == []
    assert len(full.smart_list_items) == 1


async def test_archived_tags_come_only_when_asked_for(world: World) -> None:
    """A tag archived while still linked is otherwise left out.

    Archiving a tag the usual way unlinks it too, so it is archived in storage.
    """
    smart_list = await a_smart_list(world)
    await dress_up(world, smart_list_link(smart_list), contact=False, location=False)
    (tag,) = (await _load(world, smart_list.ref_id)).tags
    async with world.uow() as uow:
        await uow.get_for(Tag).save(
            tag.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert (await _load(world, smart_list.ref_id)).tags == []
    archived = await _load(world, smart_list.ref_id, allow_archived_tags=True)
    assert [str(tag.name) for tag in archived.tags] == ["home"]


async def test_another_user_loads_my_smart_list_once_shared(world: World) -> None:
    """With its items and the access they were given."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await a_smart_list_item(world, smart_list.ref_id)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, smart_list.ref_id, as_user=bob)

    await invite(world, smart_list_link(smart_list), bob)
    result = await _load(world, smart_list.ref_id, as_user=bob)
    assert len(result.smart_list_items) == 1
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
