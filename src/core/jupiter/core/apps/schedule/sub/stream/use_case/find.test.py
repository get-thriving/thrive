"""Tests for finding schedule streams."""

from typing import Any

import pytest
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.find import (
    ScheduleStreamFindArgs,
    ScheduleStreamFindResult,
    ScheduleStreamFindUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    stream_link,
    the_first_stream,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> ScheduleStreamFindResult:
    fields: dict[str, Any] = {
        "include_notes": None,
        "include_tags": None,
        "allow_archived": None,
        "filter_ref_ids": None,
    }
    fields.update(options)
    return await world.execute(
        ScheduleStreamFindUseCase, ScheduleStreamFindArgs(**fields), as_user=as_user
    )


def _names(result: ScheduleStreamFindResult) -> list[str]:
    return sorted(str(entry.schedule_stream.name) for entry in result.entries)


async def test_the_streams_of_the_user_are_found(world: World) -> None:
    """The one the workspace starts with too, each with its owner."""
    first = await the_first_stream(world)
    await a_stream(world, "Home")

    result = await _find(world)

    assert _names(result) == sorted([str(first.name), "Home"])
    for entry in result.entries:
        assert entry.owner.ref_id == world.user_ref_id
        assert entry.access_status.access_level == AccessLevel.OWNER
        assert entry.tags == []
        assert entry.note is None


async def test_archived_streams_are_found_when_asked_for(world: World) -> None:
    """Only then."""
    first = await the_first_stream(world)
    gone = await a_stream(world, "Gone")
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=gone.ref_id)
    )

    assert _names(await _find(world)) == [str(first.name)]
    assert _names(await _find(world, allow_archived=True)) == sorted(
        [str(first.name), "Gone"]
    )


async def test_streams_are_found_by_id(world: World) -> None:
    """Those asked for alone."""
    home = await a_stream(world, "Home")
    await a_stream(world, "Work")

    assert _names(await _find(world, filter_ref_ids=[home.ref_id])) == ["Home"]
    assert (await _find(world, filter_ref_ids=[EntityId("999")])).entries == []


async def test_notes_and_tags_come_when_asked_for(world: World) -> None:
    """Only then."""
    home = await a_stream(world, "Home")
    await dress_up(world, stream_link(home), contact=False, location=False)

    plain = await _find(world, filter_ref_ids=[home.ref_id])
    (entry,) = (
        await _find(
            world, filter_ref_ids=[home.ref_id], include_notes=True, include_tags=True
        )
    ).entries

    assert plain.entries[0].note is None
    assert plain.entries[0].tags == []
    assert entry.note is not None
    assert [str(tag.name) for tag in entry.tags] == ["home"]


async def test_shared_streams_are_found_with_their_owner(world: World) -> None:
    """By those they are shared with, besides their own."""
    bob = await another_user(world)
    home = await a_stream(world, "Home")
    await invite(world, stream_link(home), bob, level=AccessLevel.READER)

    result = await _find(world, as_user=bob)

    (shared,) = [e for e in result.entries if e.schedule_stream.ref_id == home.ref_id]
    assert shared.owner.ref_id == world.user_ref_id
    assert shared.access_status.access_level == AccessLevel.READER
    assert len(result.entries) == 2


async def test_without_a_schedule_there_is_nothing_to_find(world: World) -> None:
    """The feature is off."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world)
