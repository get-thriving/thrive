"""Tests for percents, as they are shown."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.progress.percent import percent_of


@pytest.mark.parametrize(
    ("done", "total", "percent"),
    [(0, 3, 0), (1, 3, 33), (2, 3, 67), (1, 8, 13), (3, 3, 100), (299, 300, 99)],
)
def test_percents_are_whole(done: int, total: int, percent: int) -> None:
    """Rounded to the nearest, but for 100, which is all of them."""
    assert percent_of(done, total) == percent
