"""Tests for when a trial ends."""

from jupiter.core.licensing.trial import TRIAL_DAYS, trial_ends_at
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp

_START = Timestamp.from_components(2027, 3, 1, 9, 30)


def _after_days(timestamp: Timestamp, days: int) -> Timestamp:
    return timestamp.add_minutes(days * 24 * 60)


def test_a_trial_lasts_30_days_from_when_it_started() -> None:
    """With no enforcement date, it counts from the start."""
    assert TRIAL_DAYS == 30
    assert trial_ends_at(_START, None) == _after_days(_START, 30)


def test_a_trial_that_started_before_enforcement_counts_from_it() -> None:
    """Everyone who was there before the switch gets 30 days from the switch."""
    enforced_from = ADate.from_components(2027, 6, 1)

    assert trial_ends_at(_START, enforced_from) == _after_days(
        enforced_from.to_timestamp_at_start_of_day(), 30
    )


def test_a_trial_that_started_after_enforcement_counts_from_its_start() -> None:
    """Someone who signs up once licensing is on has 30 days from signing up."""
    enforced_from = ADate.from_components(2027, 1, 1)

    assert trial_ends_at(_START, enforced_from) == _after_days(_START, 30)
