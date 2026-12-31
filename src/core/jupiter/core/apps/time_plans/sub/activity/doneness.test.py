"""Tests for how done a time plan activity is."""

from jupiter.core.apps.time_plans.sub.activity.doneness import TimePlanActivityDoneness
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_an_activity_is_done_not_done_or_being_worked_on() -> None:
    """Those three."""
    assert {d.value for d in TimePlanActivityDoneness} == {
        "done",
        "not-done",
        "working",
    }


def test_a_doneness_is_stored_and_read_back() -> None:
    """By its value."""
    working = TimePlanActivityDoneness.WORKING
    assert stored_and_read_back(working) == working
    assert read(TimePlanActivityDoneness, "done") == TimePlanActivityDoneness.DONE
