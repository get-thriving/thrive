"""Tests for the targets of home tabs."""

from jupiter.core.home.sub.tab.target import HomeTabTarget
from jupiter.core.testing.codecs import read, stored


def test_a_tab_is_for_a_big_or_a_small_screen() -> None:
    """Kept by its value."""
    assert [t.value for t in HomeTabTarget] == ["big-screen", "small-screen"]
    assert stored(HomeTabTarget.SMALL_SCREEN) == "small-screen"
    assert read(HomeTabTarget, "big-screen") == HomeTabTarget.BIG_SCREEN
