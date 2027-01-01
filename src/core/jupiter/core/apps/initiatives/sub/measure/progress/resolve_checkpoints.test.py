"""Tests for filling in the days of checkpoints."""

from jupiter.core.apps.initiatives.sub.measure.progress.resolve_checkpoints import (
    DatedCheckpoint,
    resolve_checkpoints,
)
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.framework.base.adate import ADate


def test_one_without_a_day_is_at_the_end() -> None:
    """The others keep theirs."""
    end = ADate.from_str("2026-12-31")

    assert resolve_checkpoints(checkpoints((90, "2026-03-01"), (85, None)), end) == [
        DatedCheckpoint(90, ADate.from_str("2026-03-01")),
        DatedCheckpoint(85, end),
    ]
