"""Tests for the status of a vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.status import VisionStatus
from jupiter.core.testing.codecs import read, stored_and_read_back


@pytest.mark.parametrize("status", list(VisionStatus))
def test_a_status_is_stored_as_its_value(status: VisionStatus) -> None:
    """And read back the same."""
    assert stored_and_read_back(status) == status
    assert read(VisionStatus, status.value) == status


def test_there_are_drafts_active_and_old_visions() -> None:
    """No more."""
    assert {s.value for s in VisionStatus} == {"draft", "active", "old"}
