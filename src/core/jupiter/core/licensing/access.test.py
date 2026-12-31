"""Tests for where a user or an instance stands with its license."""

import pytest
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState


@pytest.mark.parametrize("state", list(AccessState))
def test_only_without_a_license_in_force_it_is_read_only(state: AccessState) -> None:
    """Trial, grace and licensed all write."""
    access = Access(
        state=state, ends_at=None, seats=None, licensee_name=None, license_ref_id=None
    )

    assert access.is_read_only is (state == AccessState.READ_ONLY)
