"""Tests for the breakdowns of a report."""

from jupiter.core.report.breakdown import ReportBreakdown
from jupiter.core.testing.codecs import read, stored


def test_is_stored_as_its_value() -> None:
    """And read back from it."""
    assert stored(ReportBreakdown.BIG_PLANS) == "big-plans"
    assert read(ReportBreakdown, "periods") == ReportBreakdown.PERIODS
