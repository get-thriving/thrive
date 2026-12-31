"""Tests for a schedule stream, a group of events."""

from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.common.url import URL
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _users() -> ScheduleStream:
    return ScheduleStream.new_schedule_stream_for_user(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        name=ScheduleStreamName("Work"),
        color=ScheduleStreamColor.BLUE,
    )


def _external() -> ScheduleStream:
    return ScheduleStream.new_schedule_stream_from_external_ical(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        name=ScheduleStreamName("Team calendar"),
        color=ScheduleStreamColor.GREEN,
        source_ical_url=URL("https://calendar.example.com/team.ics"),
    )


def test_a_stream_made_by_hand_is_the_users() -> None:
    """With no calendar to follow, and free to change."""
    stream = _users()

    assert stream.schedule_domain.ref_id == EntityId("1")
    assert stream.source == ScheduleStreamSource.USER
    assert stream.source_ical_url is None
    assert stream.can_be_modified_independently


def test_a_stream_from_a_calendar_follows_it() -> None:
    """It is changed by syncing, not by hand."""
    stream = _external()

    assert stream.source == ScheduleStreamSource.EXTERNAL_ICAL
    assert stream.source_ical_url == URL("https://calendar.example.com/team.ics")
    assert not stream.can_be_modified_independently


def test_an_update_changes_what_it_is_told_to() -> None:
    """The rest stays."""
    stream = _users()

    renamed = stream.update(
        make_domain_context(),
        name=UpdateAction.change_to(ScheduleStreamName("Home")),
        color=UpdateAction.do_nothing(),
    )
    recolored = stream.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        color=UpdateAction.change_to(ScheduleStreamColor.RED),
    )

    assert (str(renamed.name), renamed.color) == ("Home", ScheduleStreamColor.BLUE)
    assert (str(recolored.name), recolored.color) == ("Work", ScheduleStreamColor.RED)
