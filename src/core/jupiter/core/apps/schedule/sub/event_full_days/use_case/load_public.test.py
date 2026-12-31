"""Tests for loading an event of whole days that is published, by anyone."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.use_case.archive import (
    ScheduleEventFullDaysArchiveArgs,
    ScheduleEventFullDaysArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.event_full_days.use_case.load_public import (
    ScheduleEventFullDaysLoadPublicArgs,
    ScheduleEventFullDaysLoadPublicUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_full_days,
    event_full_days_link,
    stream_link,
)
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(world: World, external_id: PublishExternalId) -> object:
    return await world.execute(
        ScheduleEventFullDaysLoadPublicUseCase,
        ScheduleEventFullDaysLoadPublicArgs(external_id=external_id),
        as_user=AS_GUEST,
    )


async def test_a_published_event_is_loaded_by_anyone(world: World) -> None:
    """With what hangs off it, but not its publishing or anyone's access."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    await dress_up(world, event_full_days_link(event))
    published = await publish_entity(world, event_full_days_link(event), activate=True)

    result = await world.execute(
        ScheduleEventFullDaysLoadPublicUseCase,
        ScheduleEventFullDaysLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.schedule_event_full_days.ref_id == event.ref_id
    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only what is live is public."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    draft = await publish_entity(world, event_full_days_link(event))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A stream is not an event."""
    stream = await a_stream(world)
    published = await publish_entity(world, stream_link(stream), activate=True)

    with pytest.raises(InputValidationError, match="does not refer"):
        await _load(world, published.external_id)


async def test_an_archived_event_is_not_loaded(world: World) -> None:
    """It is gone from view."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    published = await publish_entity(world, event_full_days_link(event), activate=True)
    await world.execute(
        ScheduleEventFullDaysArchiveUseCase,
        ScheduleEventFullDaysArchiveArgs(ref_id=event.ref_id),
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        stream = await a_stream(world, as_user=u)
        created = await an_event_full_days(world, stream, as_user=u)
        return event_full_days_link(created.new_schedule_event_full_days)

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
