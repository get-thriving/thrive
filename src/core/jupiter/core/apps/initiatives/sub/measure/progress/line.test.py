"""Tests for where something should be by now."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.progress.line import value_on_line
from jupiter.framework.base.adate import ADate


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2026-01-01", 94),  # before the first point
        ("2026-01-11", 94),
        ("2026-01-16", 92),  # half way down
        ("2026-01-21", 90),
        ("2026-01-23", 89),  # steeper now
        ("2026-01-31", 85),
        ("2026-03-01", 85),  # after the last
    ],
)
def test_it_goes_in_straight_lines(day: str, expected: float) -> None:
    """From each point to the next, and is flat outside of them."""
    points = [
        (ADate.from_str("2026-01-11"), 94.0),
        (ADate.from_str("2026-01-21"), 90.0),
        (ADate.from_str("2026-01-31"), 85.0),
    ]

    assert value_on_line(points, ADate.from_str(day)) == pytest.approx(expected)
