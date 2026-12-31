"""Tests for turning a crontab into a schedule."""

from datetime import UTC, datetime

import pytest
from jupiter.framework.appform.cron.trigger import cron_trigger_from_crontab

_NOW = datetime(2026, 6, 15, 9, 0, 30, tzinfo=UTC)


def _next(crontab: str) -> datetime | None:
    trigger = cron_trigger_from_crontab(crontab)
    next_time: datetime | None = trigger.get_next_fire_time(None, _NOW)
    return next_time


def test_five_fields_are_a_plain_crontab() -> None:
    """Minute, hour, day, month and day of the week."""
    assert _next("*/5 * * * *") == datetime(2026, 6, 15, 9, 5, tzinfo=UTC)


def test_six_fields_start_with_the_second() -> None:
    """A sixth field in front says the second."""
    assert _next("45 * * * * *") == datetime(2026, 6, 15, 9, 0, 45, tzinfo=UTC)


@pytest.mark.parametrize("crontab", ["* * * *", "0 0 * * * * *", ""])
def test_any_other_number_of_fields_is_refused(crontab: str) -> None:
    """There is no telling what the fields would mean."""
    with pytest.raises(Exception, match="expected 5 or 6 whitespace-separated"):
        cron_trigger_from_crontab(crontab)
