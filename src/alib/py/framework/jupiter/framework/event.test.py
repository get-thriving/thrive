"""Tests for the events of an entity."""

import pytest
from jupiter.framework.event import EventKind


@pytest.mark.parametrize("kind", list(EventKind))
def test_only_a_removal_is_a_removal(kind: EventKind) -> None:
    """Archiving is not removing."""
    assert kind.is_removed == (kind is EventKind.REMOVED)


def test_the_kinds_are_named_as_stored() -> None:
    """The stored names are past tense verbs, and must not change."""
    assert [k.value for k in EventKind] == ["Created", "Updated", "Archived", "Removed"]
