"""Tests for changing a schedule stream."""

from typing import Any

import pytest
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.use_case.update import (
    ScheduleStreamUpdateArgs,
    ScheduleStreamUpdateUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_external_stream,
    an_ical,
    load_stream,
    stream_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    stream: ScheduleStream,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> ScheduleStream:
    result = await world.execute(
        ScheduleStreamUpdateUseCase,
        ScheduleStreamUpdateArgs(
            ref_id=stream.ref_id,
            name=(
                UpdateAction.change_to(ScheduleStreamName(changes["name"]))
                if "name" in changes
                else UpdateAction.do_nothing()
            ),
            color=(
                UpdateAction.change_to(changes["color"])
                if "color" in changes
                else UpdateAction.do_nothing()
            ),
        ),
        as_user=as_user,
    )
    return result.updated_schedule_stream


async def test_a_stream_is_renamed_and_recolored(world: World) -> None:
    """As told."""
    stream = await a_stream(world)

    updated = await _update(world, stream, name="Home", color=ScheduleStreamColor.RED)

    assert updated == await load_stream(world, stream)
    assert (str(updated.name), updated.color) == ("Home", ScheduleStreamColor.RED)


async def test_a_followed_calendar_keeps_its_name_but_takes_a_color(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The name is the calendar's; asking for it again is fine."""
    stream = await an_external_stream(world, monkeypatch, an_ical("Football club"))

    with pytest.raises(InputValidationError, match="name"):
        await _update(world, stream, name="Mine")
    updated = await _update(
        world, stream, name="Football club", color=ScheduleStreamColor.CYAN
    )

    assert (str(updated.name), updated.color) == (
        "Football club",
        ScheduleStreamColor.CYAN,
    )


async def test_a_writer_changes_a_shared_stream_but_a_reader_cannot(
    world: World,
) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.READER)
    await invite(world, stream_link(stream), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, stream, as_user=bob, name="Bob's")
    updated = await _update(world, stream, as_user=grace, name="Grace's")

    assert str(updated.name) == "Grace's"
