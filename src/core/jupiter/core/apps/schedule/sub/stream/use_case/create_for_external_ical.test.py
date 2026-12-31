"""Tests for making a schedule stream that follows an external calendar."""

import pytest
import requests
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.apps.schedule.sub.stream.use_case.create_for_external_ical import (
    ScheduleStreamCreateForExternalIcalArgs,
    ScheduleStreamCreateForExternalIcalUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    CALENDAR_URL,
    an_external_stream,
    an_ical,
    serve_ical,
    streams_of,
)
from jupiter.core.common.url import URL
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def _create(world: World) -> None:
    await world.execute(
        ScheduleStreamCreateForExternalIcalUseCase,
        ScheduleStreamCreateForExternalIcalArgs(
            source_ical_url=URL(CALENDAR_URL), color=ScheduleStreamColor.GREEN
        ),
    )


async def test_the_stream_is_named_after_the_calendar(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """And follows it from where it is served."""
    stream = await an_external_stream(world, monkeypatch, an_ical("Football club"))

    assert str(stream.name) == "Football club"
    assert stream.source == ScheduleStreamSource.EXTERNAL_ICAL
    assert stream.source_ical_url == URL(CALENDAR_URL)
    assert stream.color == ScheduleStreamColor.GREEN
    assert len(await streams_of(world)) == 2


async def test_a_calendar_without_a_name_is_named_after_its_host(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its name is a common extension, not a must."""
    stream = await an_external_stream(
        world, monkeypatch, an_ical().replace("X-WR-CALNAME:Team calendar\r\n", "")
    )

    assert str(stream.name) == "calendar.example.com"


@pytest.mark.parametrize(
    ("status_code", "fails_with", "text", "reason"),
    [
        (404, None, an_ical(), "error 404"),
        (200, requests.exceptions.Timeout(), an_ical(), "timeout"),
        (200, requests.ConnectionError("refused"), an_ical(), "refused"),
        (200, None, "not a calendar", "Failed to parse"),
    ],
)
async def test_a_calendar_that_cannot_be_had_is_refused(
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
    fails_with: Exception | None,
    text: str,
    reason: str,
) -> None:
    """With why, and no stream made."""
    serve_ical(monkeypatch, text, status_code=status_code, fails_with=fails_with)

    with pytest.raises(InputValidationError, match=reason):
        await _create(world)
    assert len(await streams_of(world)) == 1


async def test_the_calendar_is_asked_for_where_it_is(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once."""
    served = serve_ical(monkeypatch)

    await _create(world)

    assert served.asked_for == [CALENDAR_URL]
