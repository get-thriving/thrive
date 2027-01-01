"""Tests for how one checkpoint went."""

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.testing.codecs import read, stored


def test_states_go_by_their_names() -> None:
    """As the apps get them."""
    assert stored(InitiativeCheckpointState.SKIPPED) == "skipped"
    assert read(InitiativeCheckpointState, "next") is InitiativeCheckpointState.NEXT
