"""Tests for the summary of an API key."""

from jupiter.core.machine_access.sub.api_key.api_key_summary import APIKeySummary
from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.framework.base.entity_id import EntityId


def test_a_summary_shows_the_key_without_its_secret() -> None:
    """Only its last four characters."""
    summary = APIKeySummary(
        ref_id=EntityId("1"),
        name=APIKeyName("Laptop"),
        last_four_digits="cdef",
        archived=False,
    )

    assert (summary.name, summary.last_four_digits) == (APIKeyName("Laptop"), "cdef")
