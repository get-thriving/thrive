"""Tests for giving a new entity the access shared on what holds it."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.principal_type import PrincipalType
from jupiter.core.common.sub.access.sub.grant.root import AccessGrant
from jupiter.core.common.sub.access.sub.grant.service.replicate_parent_rights_for_entity import (
    ReplicateParentRightsForEntityService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    link_to,
    status_of,
    store_grant,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.entity import CrownEntity


async def _replicate(world: World, entity: CrownEntity) -> None:
    async with world.uow() as uow:
        await ReplicateParentRightsForEntityService(concept_registry()).do_it(
            world.domain_context(), uow, entity
        )


async def test_an_item_inherits_what_its_list_is_shared_with(world: World) -> None:
    """Up its parents, but not the ownership of them."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    item: SmartListItem = await a_smart_list_item(world, smart_list.ref_id)
    grant = await store_grant(world, link_to(smart_list), bob, AccessLevel.WRITER)

    await _replicate(world, item)

    bobs = await status_of(world, link_to(item), bob)
    anns = await status_of(world, link_to(item), world.user_ref_id)
    assert bobs is not None
    assert (bobs.access_level, bobs.reason, bobs.access_grant_ref_id) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
        grant.ref_id,
    )
    assert anns is not None
    assert (anns.access_level, anns.reason) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )


async def test_an_event_inherits_what_its_stream_is_shared_with(
    world: World,
) -> None:
    """Though the stream owns it by a link, and is not its parent."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event: ScheduleEventInDay = (
        await an_event_in_day(world, stream_ref_id)
    ).new_schedule_event_in_day
    grant = await store_grant(
        world, EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id), bob
    )

    await _replicate(world, event)

    status = await status_of(world, link_to(event), bob)
    assert status is not None
    assert (status.access_level, status.reason, status.access_grant_ref_id) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
        grant.ref_id,
    )


async def test_what_is_not_shared_inherits_nothing(world: World) -> None:
    """An aspect of the life plan, say."""
    async with world.uow() as uow:
        aspect, *_ = await uow.get_for(Aspect).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
    before = await status_of(world, link_to(aspect), world.user_ref_id)

    await _replicate(world, aspect)

    assert await status_of(world, link_to(aspect), world.user_ref_id) == before


async def test_a_support_entity_inherits_nothing(world: World) -> None:
    """It is not shared on its own."""
    grant = AccessGrant.new_access_grant(
        make_domain_context(),
        EntityId("1"),
        EntityLink.std(NamedEntityTag.TODO_TASK.value, EntityId("1")),
        PrincipalType.USER,
        EntityId("1"),
        AccessLevel.READER,
    )

    with pytest.raises(ValueError, match="leaf-support entity"):
        await _replicate(world, grant)
