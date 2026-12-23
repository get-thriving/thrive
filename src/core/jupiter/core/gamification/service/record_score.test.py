"""Tests for recording the score of a task."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.gamification.score_period_best import ScorePeriodBestRepository
from jupiter.core.gamification.score_source import ScoreSource
from jupiter.core.gamification.score_stats import ScoreStatsRepository
from jupiter.core.gamification.testing.builders import (
    a_plan,
    a_task,
    entries_of,
    record,
    score_log_of,
)
from jupiter.core.gamification.user_score_overview import UserScore
from jupiter.core.testing.world import World


@pytest.fixture(autouse=True)
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice never give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 99
    )


def _score(total: int, inbox_tasks: int = 1, big_plans: int = 0) -> UserScore:
    return UserScore(
        total_score=total, inbox_task_cnt=inbox_tasks, big_plan_cnt=big_plans
    )


async def test_a_task_not_finished_is_not_scored(world: World) -> None:
    """Nothing is written."""
    task = await a_task(world, InboxTaskStatus.IN_PROGRESS)

    assert await record(world, task) is None
    assert await entries_of(world) == []


async def test_a_done_task_counts_in_every_period(world: World) -> None:
    """And is the best of each so far."""
    task = await a_task(world, difficulty=Difficulty.HARD)

    result = await record(world, task)

    assert result is not None
    assert result.latest_task_score == 5
    assert result.has_lucky_puppy_bonus is False
    overview = result.score_overview
    for name in overview.__dataclass_fields__:
        assert getattr(overview, name) == _score(5), name
    [entry] = await entries_of(world)
    assert (entry.source, entry.task_ref_id, entry.score) == (
        ScoreSource.INBOX_TASK,
        task.ref_id,
        5,
    )


async def test_what_is_written_is_what_is_told(world: World) -> None:
    """Six stats, and twelve bests, all for the day of the recording."""
    big_plan = await a_plan(world, difficulty=Difficulty.MEDIUM)

    await record(world, big_plan)

    log = await score_log_of(world)
    async with world.uow() as uow:
        stats = await uow.get(ScoreStatsRepository).find_all(log.ref_id)
        bests = await uow.get(ScorePeriodBestRepository).find_all(log.ref_id)
    assert {(s.period, s.timeline) for s in stats} == {
        (RecurringTaskPeriod.DAILY, "2026,Q2,Jun,W25,D1"),
        (RecurringTaskPeriod.WEEKLY, "2026,Q2,Jun,W25"),
        (RecurringTaskPeriod.MONTHLY, "2026,Q2,Jun"),
        (RecurringTaskPeriod.QUARTERLY, "2026,Q2"),
        (RecurringTaskPeriod.YEARLY, "2026"),
        (None, "Lifetime"),
    }
    assert all(s.to_user_score() == _score(25, 0, 1) for s in stats)
    assert len(bests) == 12
    assert all(b.to_user_score() == _score(25, 0, 1) for b in bests)


async def test_a_task_counts_on_the_day_it_was_done(world: World) -> None:
    """Not on the day it is recorded, as when the stats run catches up."""
    task = await a_task(world)
    world.time.advance(days=1)

    await record(world, task)

    log = await score_log_of(world)
    async with world.uow() as uow:
        stats = await uow.get(ScoreStatsRepository).find_all(log.ref_id)
    assert {s.timeline for s in stats if s.period == RecurringTaskPeriod.DAILY} == {
        "2026,Q2,Jun,W25,D1"
    }


async def test_a_task_is_scored_once(world: World) -> None:
    """Recording it again changes nothing."""
    task = await a_task(world)
    await record(world, task)

    assert await record(world, task) is None

    assert len(await entries_of(world)) == 1
    log = await score_log_of(world)
    async with world.uow() as uow:
        stats = await uow.get(ScoreStatsRepository).find_all(log.ref_id)
    assert all(s.total_score == 1 for s in stats)


async def test_scores_add_up_and_failures_take_away(world: World) -> None:
    """Down to nothing at worst; the best stays where it was."""
    await record(world, await a_task(world, difficulty=Difficulty.MEDIUM))
    await record(world, await a_plan(world, difficulty=Difficulty.EASY))
    result = await record(
        world, await a_task(world, InboxTaskStatus.NOT_DONE, difficulty=Difficulty.HARD)
    )

    assert result is not None
    assert result.latest_task_score == -5
    assert result.score_overview.daily_score == _score(7, 2, 1)
    assert result.score_overview.best_lifetime_daily_score == _score(12, 1, 1)

    result = await record(world, await a_plan(world, BigPlanStatus.NOT_DONE))
    assert result is not None
    assert result.score_overview.lifetime_score == _score(0, 2, 2)


async def test_the_best_is_kept_when_a_new_period_starts(world: World) -> None:
    """While the score of the new period starts over."""
    await record(world, await a_task(world, difficulty=Difficulty.HARD))
    world.time.advance(days=1)

    result = await record(world, await a_task(world))

    assert result is not None
    overview = result.score_overview
    assert overview.daily_score == _score(1)
    assert overview.weekly_score == _score(6, 2)
    assert overview.best_quarterly_daily_score == _score(5)
    assert overview.best_yearly_daily_score == _score(5)
    assert overview.best_lifetime_daily_score == _score(5)
    assert overview.best_quarterly_weekly_score == _score(6, 2)


async def test_a_new_quarter_has_a_best_of_its_own(world: World) -> None:
    """The year and the lifetime keep theirs."""
    await record(world, await a_task(world, difficulty=Difficulty.HARD))
    world.time.advance(days=20)

    result = await record(world, await a_task(world))

    assert result is not None
    overview = result.score_overview
    assert overview.quarterly_score == _score(1)
    assert overview.best_quarterly_daily_score == _score(1)
    assert overview.best_yearly_daily_score == _score(5)
    assert overview.best_lifetime_daily_score == _score(5)
    assert overview.yearly_score == _score(6, 2)
