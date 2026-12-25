"""Tests for giving a moved entity the rights of the shared entity it moved into."""

from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.refresh_parent_rights_for_entity import (
    RefreshParentRightsForEntityService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    grant_of,
    invite,
    link_to,
    status_of,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def _stream(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, ref_id)


async def _move(
    world: World, event: ScheduleEventInDay, stream_ref_id: EntityId
) -> ScheduleEventInDay:
    ctx = world.domain_context()
    async with world.uow() as uow:
        moved = await uow.get_for(ScheduleEventInDay).save(
            event.change_schedule_stream(ctx, schedule_stream_ref_id=stream_ref_id)
        )
        await RefreshParentRightsForEntityService(concept_registry()).do_it(
            ctx, uow, moved
        )
    return moved


async def test_what_moves_into_a_shared_entity_is_its_owners(world: World) -> None:
    """Its old owner keeps what the shared entity gives them, as others there do."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    anns_stream = await a_schedule_stream(world)
    await invite(world, _stream(anns_stream), bob, level=AccessLevel.WRITER)
    await invite(world, _stream(anns_stream), cat)
    bobs_stream = await a_schedule_stream(world, as_user=bob)
    event = (
        await an_event_in_day(world, bobs_stream, as_user=bob)
    ).new_schedule_event_in_day

    moved = await _move(world, event, anns_stream)

    anns = await status_of(world, link_to(moved), world.user_ref_id)
    bobs = await status_of(world, link_to(moved), bob)
    cats = await status_of(world, link_to(moved), cat)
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
    assert cats is not None
    assert (cats.access_level, cats.reason) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
    )
    assert await grant_of(world, link_to(moved), bob) is None


async def test_what_moves_out_of_a_shared_entity_is_no_longer_shared_by_it(
    world: World,
) -> None:
    """While what was shared on the entity itself stays."""
    cat = await another_user(world, "Cat", "cat@example.com")
    dan = await another_user(world, "Dan", "dan@example.com")
    shared = await a_schedule_stream(world)
    await invite(world, _stream(shared), cat)
    private = await a_schedule_stream(world)
    event = (await an_event_in_day(world, shared)).new_schedule_event_in_day
    await invite(world, link_to(event), dan, level=AccessLevel.WRITER)

    moved = await _move(world, event, private)

    anns = await status_of(world, link_to(moved), world.user_ref_id)
    dans = await status_of(world, link_to(moved), dan)
    assert anns is not None
    assert anns.access_level == AccessLevel.OWNER
    assert await status_of(world, link_to(moved), cat) is None
    assert dans is not None
    assert (dans.access_level, dans.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
