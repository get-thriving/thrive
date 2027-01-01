"""Tests for a checkpoint."""

from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_a_checkpoint_is_stored_and_read() -> None:
    """With its day, or at the end of the initiative."""
    by_march = InitiativeCheckpoint(90.5, ADate.from_str("2026-03-01"))

    assert stored_and_read_back(by_march) == by_march
    assert read(InitiativeCheckpoint, {"value": 90, "date": None}) == (
        InitiativeCheckpoint(90, None)
    )
