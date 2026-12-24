"""Tests for loading an event of whole days of a published stream, by anyone."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.use_case.load_public_from_schedule_stream import (
    ScheduleEventFullDaysLoadPublicFromScheduleStreamArgs,
    ScheduleEventFullDaysLoadPublicFromScheduleStreamUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_full_days,
    event_full_days_link,
    stream_link,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _load(
    world: World, external_id: PublishExternalId, ref_id: EntityId
) -> object:
    return await world.execute(
        ScheduleEventFullDaysLoadPublicFromScheduleStreamUseCase,
        ScheduleEventFullDaysLoadPublicFromScheduleStreamArgs(
            external_id=external_id, ref_id=ref_id
        ),
        as_user=AS_GUEST,
    )


async def test_an_event_of_a_published_stream_is_loaded_by_anyone(
    world: World,
) -> None:
    """Though the event itself is not published."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    published = await publish_entity(world, stream_link(stream), activate=True)

    result = await world.execute(
        ScheduleEventFullDaysLoadPublicFromScheduleStreamUseCase,
        ScheduleEventFullDaysLoadPublicFromScheduleStreamArgs(
            external_id=published.external_id, ref_id=event.ref_id
        ),
        as_user=AS_GUEST,
    )

    assert result.schedule_event_full_days.ref_id == event.ref_id
    assert result.publish_entity is None
    assert result.access_status is None


async def test_an_event_of_another_stream_is_not_loaded(world: World) -> None:
    """Publishing a stream shows its events alone."""
    stream = await a_stream(world)
    other = await a_stream(world, "Private")
    hidden = (await an_event_full_days(world, other)).new_schedule_event_full_days
    published = await publish_entity(world, stream_link(stream), activate=True)

    with pytest.raises(InputValidationError, match="does not belong"):
        await _load(world, published.external_id, hidden.ref_id)


async def test_an_event_of_another_workspace_is_not_loaded(world: World) -> None:
    """Even through a published stream of this one."""
    bob = await another_user(world)
    stream = await a_stream(world)
    bobs = (
        await an_event_full_days(world, await a_stream(world, as_user=bob), as_user=bob)
    ).new_schedule_event_full_days
    published = await publish_entity(world, stream_link(stream), activate=True)

    with pytest.raises(InputValidationError):
        await _load(world, published.external_id, bobs.ref_id)


async def test_a_stream_still_a_draft_shows_nothing(world: World) -> None:
    """Only what is live is public."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    draft = await publish_entity(world, stream_link(stream))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id, event.ref_id)


async def test_a_published_event_is_not_a_published_stream(world: World) -> None:
    """The way in is the stream."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    published = await publish_entity(world, event_full_days_link(event), activate=True)

    with pytest.raises(InputValidationError, match="schedule stream"):
        await _load(world, published.external_id, event.ref_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return stream_link(await a_stream(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id, EntityId("1"))
