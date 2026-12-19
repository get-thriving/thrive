"""Tests for the status of a published entity."""

from jupiter.core.common.sub.publish.sub.entity.status import PublishEntityStatus
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_an_entity_is_a_draft_or_active() -> None:
    """Only an active one is public."""
    assert [status.value for status in PublishEntityStatus] == ["draft", "active"]
    assert read(PublishEntityStatus, "active") is PublishEntityStatus.ACTIVE
    assert stored_and_read_back(PublishEntityStatus.DRAFT) is PublishEntityStatus.DRAFT
