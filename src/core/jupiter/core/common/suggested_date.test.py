"""Tests for a suggested date for an inbox task."""

from jupiter.core.common.suggested_date import SuggestedDate
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_goes_to_the_database_and_back() -> None:
    """The date and why it was suggested."""
    suggested = SuggestedDate(
        date=ADate.from_str("2026-12-24"), description="Before the holidays"
    )

    raw = stored(suggested)

    assert isinstance(raw, dict)
    assert raw["description"] == "Before the holidays"
    assert stored_and_read_back(suggested) == suggested
