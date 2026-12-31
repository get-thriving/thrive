"""Tests for finding who owns a new entity because they own what it is made in."""

from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.find_inherited_owner import (
    FindInheritedOwnerService,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    link_to,
    store_grant,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import CrownEntity


async def _inherited_owner(world: World, entity: CrownEntity) -> EntityId | None:
    async with world.uow() as uow:
        return await FindInheritedOwnerService(concept_registry()).do_it(uow, entity)


async def test_an_item_is_owned_by_who_owns_its_list(world: World) -> None:
    """Not by who else the list is shared with."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await store_grant(world, link_to(smart_list), bob, AccessLevel.WRITER)
    item = await a_smart_list_item(world, smart_list.ref_id)

    assert await _inherited_owner(world, item) == world.user_ref_id


async def test_an_event_is_owned_by_who_owns_its_stream(world: World) -> None:
    """Though the stream owns it by a link, and is not its parent."""
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day

    assert await _inherited_owner(world, event) == world.user_ref_id


async def test_what_is_made_in_nothing_shared_has_no_inherited_owner(
    world: World,
) -> None:
    """A smart list sits in the collection of the workspace, an aspect in the plan."""
    smart_list = await a_smart_list(world)
    async with world.uow() as uow:
        aspect, *_ = await uow.get_for(Aspect).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )

    assert await _inherited_owner(world, smart_list) is None
    assert await _inherited_owner(world, aspect) is None
