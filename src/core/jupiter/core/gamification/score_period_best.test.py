"""Tests for the best score of a period."""

import dataclasses

import pytest
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.score_period_best import ScorePeriodBest
from jupiter.core.gamification.score_stats import ScoreStats
from jupiter.core.gamification.user_score_overview import UserScore
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_LOG = EntityId("2")


def _best(
    period: RecurringTaskPeriod | None = RecurringTaskPeriod.YEARLY,
    sub_period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
) -> ScorePeriodBest:
    return ScorePeriodBest.new_score_period_best(
        make_domain_context(), _LOG, period, "2026", sub_period
    )


def _stats(total: int, inbox_tasks: int, big_plans: int) -> ScoreStats:
    stats = ScoreStats.new_score_stats(
        make_domain_context(), _LOG, RecurringTaskPeriod.WEEKLY, "2026,Q2,M6,W25"
    )
    return dataclasses.replace(
        stats, total_score=total, inbox_task_cnt=inbox_tasks, big_plan_cnt=big_plans
    )


def test_a_new_best_is_nothing_yet() -> None:
    """For the period, timeline and sub period given."""
    best = _best()

    assert best.score_log.ref_id == _LOG
    assert best.key == (
        _LOG,
        RecurringTaskPeriod.YEARLY,
        "2026",
        RecurringTaskPeriod.WEEKLY,
    )
    assert best.raw_key == best.key
    assert best.to_user_score() == UserScore.new()


def test_a_lifetime_best_has_no_period() -> None:
    """And any sub period."""
    assert _best(None, RecurringTaskPeriod.YEARLY).period is None


@pytest.mark.parametrize(
    ("period", "sub_period"),
    [
        (RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY),
        (RecurringTaskPeriod.QUARTERLY, RecurringTaskPeriod.YEARLY),
    ],
)
def test_the_sub_period_cannot_be_longer_than_the_period(
    period: RecurringTaskPeriod, sub_period: RecurringTaskPeriod
) -> None:
    """The best week of a day makes no sense."""
    with pytest.raises(InputValidationError):
        _best(period, sub_period)


def test_a_higher_score_becomes_the_best() -> None:
    """With its counts."""
    best = _best().update_to_max(make_domain_context(), _stats(10, 3, 1))

    assert best.to_user_score() == UserScore(
        total_score=10, inbox_task_cnt=3, big_plan_cnt=1
    )


def test_a_lower_score_leaves_the_best_as_it_is() -> None:
    """Counts too."""
    ctx = make_domain_context()
    best = (
        _best().update_to_max(ctx, _stats(10, 3, 1)).update_to_max(ctx, _stats(4, 9, 9))
    )

    assert best.to_user_score() == UserScore(
        total_score=10, inbox_task_cnt=3, big_plan_cnt=1
    )


def test_an_equal_score_takes_the_latest_counts() -> None:
    """As the same period keeps counting up."""
    ctx = make_domain_context()
    best = (
        _best()
        .update_to_max(ctx, _stats(10, 3, 1))
        .update_to_max(ctx, _stats(10, 4, 1))
    )

    assert best.to_user_score() == UserScore(
        total_score=10, inbox_task_cnt=4, big_plan_cnt=1
    )
