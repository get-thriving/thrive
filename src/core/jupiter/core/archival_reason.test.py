"""Tests for why an entity was archived."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.codecs import read, stored, stored_and_read_back


@pytest.mark.parametrize("reason", list(JupiterArchivalReason))
def test_goes_to_the_database_and_back(reason: JupiterArchivalReason) -> None:
    """Each reason is stored as its name."""
    assert stored(reason) == reason.value
    assert stored_and_read_back(reason) is reason


def test_the_reasons_are_who_archived_it() -> None:
    """A person, the garbage collector, a sync, or an admin."""
    assert [r.value for r in JupiterArchivalReason] == ["user", "gc", "sync", "admin"]


def test_an_unknown_reason_is_not_read() -> None:
    """A value that is not a reason fails to decode."""
    with pytest.raises(Exception, match="expired"):
        read(JupiterArchivalReason, "expired")
