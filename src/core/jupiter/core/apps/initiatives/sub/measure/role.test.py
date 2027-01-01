"""Tests for the role something has in an initiative."""

from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.testing.codecs import read, stored


def test_roles_are_stored_by_their_names() -> None:
    """As they are in the table."""
    assert stored(InitiativeMeasureRole.OUTCOME) == "outcome"
    assert read(InitiativeMeasureRole, "effort") is InitiativeMeasureRole.EFFORT
