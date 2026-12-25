"""Tests for the overview of the scores of a user."""

from jupiter.core.gamification.user_score_overview import UserScore, UserScoreOverview
from jupiter.core.testing.codecs import stored_and_read_back


def test_a_new_score_is_nothing() -> None:
    """No points and no tasks."""
    assert UserScore.new() == UserScore(total_score=0, inbox_task_cnt=0, big_plan_cnt=0)


def test_is_stored_and_read_back() -> None:
    """Every score in its place."""
    scores = {
        name: UserScore(total_score=i, inbox_task_cnt=i + 1, big_plan_cnt=i + 2)
        for i, name in enumerate(UserScoreOverview.__dataclass_fields__)
    }
    overview = UserScoreOverview(**scores)

    assert stored_and_read_back(overview) == overview


def test_an_empty_overview_is_nothing_everywhere() -> None:
    """Every score and every best."""
    overview = UserScoreOverview.empty()

    for name in overview.__dataclass_fields__:
        assert getattr(overview, name) == UserScore.new(), name
