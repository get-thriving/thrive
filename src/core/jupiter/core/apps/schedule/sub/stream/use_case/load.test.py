"""Tests for loading a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.service.load import ScheduleStreamLoadResult
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.load import (
    ScheduleStreamLoadArgs,
    ScheduleStreamLoadUseCase,
)
from jupiter.core.apps.schedule.testing.builders import a_stream, stream_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    stream: ScheduleStream,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> ScheduleStreamLoadResult:
    return await world.execute(
        ScheduleStreamLoadUseCase,
        ScheduleStreamLoadArgs(ref_id=stream.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_the_owner_loads_a_stream_with_what_hangs_off_it(world: World) -> None:
    """Its note, tags and publishing, and their own access."""
    stream = await a_stream(world)
    await dress_up(
        world, stream_link(stream), contact=False, location=False, publish=True
    )

    result = await _load(world, stream)

    assert result.schedule_stream.ref_id == stream.ref_id
    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.publish_entity is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_stream_is_loaded_only_when_asked(world: World) -> None:
    """Otherwise it is not there."""
    stream = await a_stream(world)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=stream.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, stream)
    assert (await _load(world, stream, allow_archived=True)).schedule_stream.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """Reading needs a grant."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.READER)

    result = await _load(world, stream, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, stream, as_user=grace)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
