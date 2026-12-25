"""Tests for the source of a score."""

from jupiter.core.gamification.score_source import ScoreSource
from jupiter.core.testing.codecs import read, stored


def test_is_stored_as_its_value() -> None:
    """And read back from it."""
    assert stored(ScoreSource.BIG_PLAN) == "big-plan"
    assert read(ScoreSource, "inbox-task") == ScoreSource.INBOX_TASK
