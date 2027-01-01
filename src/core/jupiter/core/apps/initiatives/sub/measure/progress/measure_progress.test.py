"""Tests for how an outcome or an effort is going."""

import datetime

from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.core.testing.codecs import encoded_in
from jupiter.framework.base.adate import ADate
from jupiter.framework.realm.realm import WebRealm


def test_it_goes_to_the_apps() -> None:
    """With nothing where there is nothing to say."""
    progress = InitiativeMeasureProgress(
        state=InitiativeProgressState.HOLDING,
        percent=100,
        expected_percent=None,
        current=85,
        expected=None,
        checkpoints=[],
        start_value=93,
        since=None,
        done_cnt=None,
        total_cnt=None,
        holding_since=ADate.from_str("2026-03-01"),
        holding_until=ADate.from_str("2026-09-01"),
    )

    assert encoded_in(progress, WebRealm) == {
        "state": "holding",
        "percent": 100,
        "expected_percent": None,
        "current": 85,
        "expected": None,
        "checkpoints": [],
        "start_value": 93,
        "since": None,
        "done_cnt": None,
        "total_cnt": None,
        "holding_since": datetime.date(2026, 3, 1),
        "holding_until": datetime.date(2026, 9, 1),
    }
