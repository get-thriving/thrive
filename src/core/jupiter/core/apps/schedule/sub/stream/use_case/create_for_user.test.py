"""Tests for making a schedule stream by hand."""

import pytest
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    stream_link,
    streams_of,
    the_schedule_domain,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, status_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_stream_is_made_in_the_users_schedule(world: World) -> None:
    """Besides the one the workspace starts with, and owned by its maker."""
    stream = await a_stream(world, "Home", ScheduleStreamColor.RED)

    domain = await the_schedule_domain(world)
    assert stream.schedule_domain.ref_id == domain.ref_id
    assert (str(stream.name), stream.color) == ("Home", ScheduleStreamColor.RED)
    assert stream.source == ScheduleStreamSource.USER
    assert [s.ref_id for s in await streams_of(world)][-1] == stream.ref_id
    assert len(await streams_of(world)) == 2
    status = await status_of(world, stream_link(stream), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_each_user_makes_it_in_their_own_schedule(world: World) -> None:
    """Not in that of anyone else."""
    bob = await another_user(world)

    stream = await a_stream(world, as_user=bob)

    assert stream.schedule_domain.ref_id != (await the_schedule_domain(world)).ref_id
    assert len(await streams_of(world)) == 1


async def test_without_a_schedule_there_are_no_streams(world: World) -> None:
    """The feature is off."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await a_stream(world)
