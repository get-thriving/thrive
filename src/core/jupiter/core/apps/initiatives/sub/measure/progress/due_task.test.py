"""Tests for one time a habit or a chore was due."""

from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
from jupiter.framework.base.adate import ADate

_MONDAY, _TUESDAY = ADate.from_str("2026-06-15"), ADate.from_str("2026-06-16")


def test_it_is_judged_once_done_or_over() -> None:
    """On the day it is due there is still time."""
    assert not DueTask(_MONDAY, None).is_to_judge(_MONDAY)
    assert DueTask(_MONDAY, None).is_to_judge(_TUESDAY)
    assert DueTask(_TUESDAY, _MONDAY).is_to_judge(_MONDAY)
