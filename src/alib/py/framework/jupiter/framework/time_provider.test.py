"""Tests for time providers."""

import contextvars
from unittest.mock import patch

import pendulum
import pytest
from jupiter.framework.time_provider import (
    CronRunTimeProvider,
    PerRequestTimeProvider,
    TimeProvider,
)
from pendulum.tz.timezone import UTC


def test_time_provider_date_matches_frozen_construction_time() -> None:
    """The base provider keeps date and time frozen at construction."""
    construction = pendulum.datetime(2026, 7, 1, 12, 0, tz=UTC)
    with patch(
        "jupiter.framework.time_provider.pendulum.now", return_value=construction
    ):
        provider = TimeProvider()

    assert str(provider.get_current_date()) == "2026-07-01"
    assert provider.get_current_time().as_date() == construction.date()


def test_per_request_get_current_date_uses_request_time_not_construction_time() -> None:
    """MOTD and other daily logic must follow the request clock, not process start."""
    construction = pendulum.datetime(2026, 7, 1, 12, 0, tz=UTC)
    request = pendulum.datetime(2026, 8, 14, 12, 0, tz=UTC)

    with patch(
        "jupiter.framework.time_provider.pendulum.now", return_value=construction
    ):
        provider = PerRequestTimeProvider()

    with patch("jupiter.framework.time_provider.pendulum.now", return_value=request):
        provider.set_request_time()

    assert str(provider.get_current_date()) == "2026-08-14"
    assert provider.get_current_time().as_date() == request.date()


def test_a_per_request_provider_needs_the_request_time_set() -> None:
    """Outside a request there is no time to give."""
    provider = PerRequestTimeProvider()

    with pytest.raises(Exception, match="Invalid time provider state"):
        contextvars.Context().run(provider.get_current_time)


def test_a_cron_provider_follows_the_clock() -> None:
    """Each call reads the clock again."""
    provider = CronRunTimeProvider()
    first = pendulum.datetime(2026, 7, 1, 12, 0, tz=UTC)
    later = pendulum.datetime(2026, 7, 2, 12, 0, tz=UTC)

    with patch("jupiter.framework.time_provider.pendulum.now", return_value=first):
        at_first = provider.get_current_time()
    with patch("jupiter.framework.time_provider.pendulum.now", return_value=later):
        at_later = provider.get_current_time()
    with patch("jupiter.framework.time_provider.pendulum.today", return_value=later):
        today = provider.get_current_date()

    assert at_first.as_date() == first.date()
    assert at_later.as_date() == later.date()
    assert str(today) == "2026-07-02"
