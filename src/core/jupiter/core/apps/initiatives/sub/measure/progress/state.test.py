"""Tests for how an outcome or an effort is going."""

from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.core.testing.codecs import read, stored


def test_states_go_by_their_names() -> None:
    """As the apps get them."""
    assert stored(InitiativeProgressState.NOT_STARTED) == "not-started"
    assert read(InitiativeProgressState, "holding") is InitiativeProgressState.HOLDING
