"""Tests for the score stats of a period."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.gamification.score_log_entry import ScoreLogEntry
from jupiter.core.gamification.score_stats import ScoreStats
from jupiter.core.gamification.testing.builders import a_plan, a_task
from jupiter.core.gamification.user_score_overview import UserScore
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

_LOG = EntityId("2")


@pytest.fixture(autouse=True)
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice never give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 99
    )


def _new(period: RecurringTaskPeriod | None = RecurringTaskPeriod.DAILY) -> ScoreStats:
    return ScoreStats.new_score_stats(make_domain_context(), _LOG, period, "2026,Q2")


def test_new_stats_are_empty() -> None:
    """For the period and timeline given."""
    stats = _new()

    assert stats.score_log.ref_id == _LOG
    assert stats.period == RecurringTaskPeriod.DAILY
    assert stats.timeline == "2026,Q2"
    assert stats.to_user_score() == UserScore.new()


def test_the_key_is_the_log_the_period_and_the_timeline() -> None:
    """Lifetime stats have no period."""
    assert _new().key == (_LOG, RecurringTaskPeriod.DAILY, "2026,Q2")
    assert _new(None).key == (_LOG, None, "2026,Q2")
    assert _new().raw_key == _new().key


async def test_scores_add_up_and_are_counted_by_source(world: World) -> None:
    """A task or a big plan each time."""
    task = await a_task(world, difficulty=Difficulty.HARD)
    big_plan = await a_plan(world, difficulty=Difficulty.MEDIUM)
    ctx = world.domain_context()

    stats = (
        _new()
        .merge_score(ctx, ScoreLogEntry.new_from_inbox_task(ctx, _LOG, task))
        .merge_score(ctx, ScoreLogEntry.new_from_big_plan(ctx, _LOG, big_plan))
    )

    assert stats.to_user_score() == UserScore(
        total_score=30, inbox_task_cnt=1, big_plan_cnt=1
    )


async def test_the_total_never_goes_below_zero(world: World) -> None:
    """Failures count, but only take away what was won."""
    done = await a_task(world, difficulty=Difficulty.MEDIUM)
    failed = await a_plan(world, BigPlanStatus.NOT_DONE)
    also_failed = await a_task(world, InboxTaskStatus.NOT_DONE)
    ctx = world.domain_context()

    stats = (
        _new()
        .merge_score(ctx, ScoreLogEntry.new_from_inbox_task(ctx, _LOG, done))
        .merge_score(ctx, ScoreLogEntry.new_from_big_plan(ctx, _LOG, failed))
    )
    assert stats.total_score == 0

    stats = stats.merge_score(
        ctx, ScoreLogEntry.new_from_inbox_task(ctx, _LOG, also_failed)
    )
    assert stats.to_user_score() == UserScore(
        total_score=0, inbox_task_cnt=2, big_plan_cnt=1
    )


def test_the_score_at_a_date_is_at_the_date_it_was_made() -> None:
    """Whatever the timeline."""
    ctx = make_domain_context(Timestamp.from_components(2026, 3, 4, 23, 0))

    stats = ScoreStats.new_score_stats(ctx, _LOG, RecurringTaskPeriod.WEEKLY, "x")

    at_date = stats.to_user_score_at_date()
    assert at_date.date == ADate.from_str("2026-03-04")
    assert (at_date.total_score, at_date.inbox_task_cnt, at_date.big_plan_cnt) == (
        0,
        0,
        0,
    )
