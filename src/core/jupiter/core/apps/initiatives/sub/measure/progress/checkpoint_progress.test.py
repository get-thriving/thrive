"""Tests for the progress of one checkpoint."""

import datetime

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_progress import (
    InitiativeCheckpointProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.testing.codecs import encoded_in
from jupiter.framework.base.adate import ADate
from jupiter.framework.realm.realm import WebRealm


def test_it_goes_to_the_apps() -> None:
    """With its day, even if the target had none."""
    progress = InitiativeCheckpointProgress(
        value=90,
        date=ADate.from_str("2026-03-01"),
        state=InitiativeCheckpointState.REACHED,
        actual=89.5,
        actual_on=ADate.from_str("2026-02-22"),
        done_cnt=None,
        total_cnt=None,
    )

    assert encoded_in(progress, WebRealm) == {
        "value": 90,
        "date": datetime.date(2026, 3, 1),
        "state": "reached",
        "actual": 89.5,
        "actual_on": datetime.date(2026, 2, 22),
        "done_cnt": None,
        "total_cnt": None,
    }
