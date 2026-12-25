"""Tests for the status of an access request."""

import pytest
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_a_request_is_requested_then_accepted_or_rejected() -> None:
    """The three states it goes through."""
    assert [status.value for status in AccessRequestStatus] == [
        "requested",
        "accepted",
        "rejected",
    ]


@pytest.mark.parametrize("status", list(AccessRequestStatus))
def test_a_status_is_stored_and_read_back(status: AccessRequestStatus) -> None:
    """As its value."""
    assert stored_and_read_back(status) == status
    assert read(AccessRequestStatus, status.value) == status
