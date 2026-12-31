"""Tests for what a time plan activity can be aimed at."""

from jupiter.core.apps.time_plans.sub.activity.target import TimePlanActivityTarget
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_an_activity_aims_at_tasks_habits_chores_their_stacks_or_big_plans() -> None:
    """Those seven kinds."""
    assert {t.value for t in TimePlanActivityTarget} == {
        "inbox-task",
        "todo-task",
        "habit",
        "habit-stack",
        "chore",
        "chore-stack",
        "big-plan",
    }


def test_a_target_is_stored_and_read_back() -> None:
    """By its value."""
    chore = TimePlanActivityTarget.CHORE
    assert stored_and_read_back(chore) == chore
    assert read(TimePlanActivityTarget, "big-plan") == TimePlanActivityTarget.BIG_PLAN
