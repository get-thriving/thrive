"""Tests for the history of the scores of a user."""

from jupiter.core.gamification.user_score_history import (
    UserScoreAtDate,
    UserScoreHistory,
)
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """With the scores of each period in order."""
    day = UserScoreAtDate(
        date=ADate.from_str("2026-06-15"),
        total_score=3,
        inbox_task_cnt=2,
        big_plan_cnt=0,
    )
    week = UserScoreAtDate(
        date=ADate.from_str("2026-06-08"),
        total_score=30,
        inbox_task_cnt=5,
        big_plan_cnt=1,
    )
    history = UserScoreHistory(
        daily_scores=[day, day],
        weekly_scores=[week],
        monthly_scores=[],
        quarterly_scores=[],
    )

    assert stored_and_read_back(history) == history
