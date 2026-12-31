"""Tests for finding the entities whose access an event of a grant changed."""

import json

from jupiter.core.common.sub.access.sub.status.service.affected_entities_for_access_grant_event import (
    AffectedEntitiesForAccessGrantEventService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    the_grant_of,
    todo_link,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, realm_codec_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.realm.realm import EventStoreRealm


def _event_data(entity: EntityLink | None) -> str:
    if entity is None:
        return json.dumps({"access_level": "reader"})
    encoded = (
        realm_codec_registry().get_encoder(EntityLink, EventStoreRealm).encode(entity)
    )
    return json.dumps({"entity": encoded})


async def _affected(
    world: World, grant_ref_id: EntityId, event_data: str
) -> set[EntityLink]:
    async with world.uow() as uow:
        return await AffectedEntitiesForAccessGrantEventService().do_it(
            uow, realm_codec_registry(), grant_ref_id, event_data
        )


async def test_the_entities_a_grant_gives_access_to_are_affected(
    world: World,
) -> None:
    """The one it is on and those that inherit from it."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    stream = EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    await invite(world, stream, bob)
    grant = await the_grant_of(world, stream, bob)

    affected = await _affected(world, grant.ref_id, _event_data(None))

    assert affected == {
        stream,
        EntityLink.std(NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id),
    }


async def test_a_grant_with_no_access_left_affects_what_the_event_says(
    world: World,
) -> None:
    """Once revoked, say."""
    todo = todo_link(EntityId("7"))

    affected = await _affected(world, EntityId("404"), _event_data(todo))

    assert affected == {todo}


async def test_an_event_that_says_nothing_affects_nothing(world: World) -> None:
    """Or says something that is not a link."""
    todo = await a_todo(world)
    del todo

    assert await _affected(world, EntityId("404"), _event_data(None)) == set()
    assert (
        await _affected(world, EntityId("404"), json.dumps({"entity": "nonsense"}))
        == set()
    )
