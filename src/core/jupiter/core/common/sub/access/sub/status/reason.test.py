"""Tests for why a user has access to an entity."""

import pytest
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_access_comes_from_a_grant_or_from_a_parent() -> None:
    """A grant on the entity itself, or one inherited from up the tree."""
    assert {reason.value for reason in AccessStatusReason} == {"grant", "inherited"}


@pytest.mark.parametrize("reason", list(AccessStatusReason))
def test_a_reason_is_stored_and_read_back(reason: AccessStatusReason) -> None:
    """As its value."""
    assert stored_and_read_back(reason) == reason
    assert read(AccessStatusReason, reason.value) == reason
