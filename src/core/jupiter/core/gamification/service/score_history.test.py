"""Tests for the history of the scores of a user."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.gamification.service.score_history import ScoreHistoryService
from jupiter.core.gamification.testing.builders import a_task, record
from jupiter.core.gamification.user_score_history import UserScoreHistory
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


@pytest.fixture(autouse=True)
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice never give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 99
    )


async def _history(world: World) -> UserScoreHistory:
    user = await world.user()
    async with world.uow() as uow:
        return await ScoreHistoryService().do_it(
            uow, user, world.time.get_current_time()
        )


async def test_with_nothing_scored_there_is_no_history(world: World) -> None:
    """For any period."""
    assert await _history(world) == UserScoreHistory(
        daily_scores=[], weekly_scores=[], monthly_scores=[], quarterly_scores=[]
    )


async def test_each_period_has_a_score_for_when_it_started(world: World) -> None:
    """At the day of its first score."""
    await record(world, await a_task(world, difficulty=Difficulty.HARD))
    world.time.advance(days=2)
    await record(world, await a_task(world))

    history = await _history(world)

    assert [(s.date, s.total_score) for s in history.daily_scores] == [
        (ADate.from_str("2026-06-15"), 5),
        (ADate.from_str("2026-06-17"), 1),
    ]
    assert [
        (s.date, s.total_score, s.inbox_task_cnt) for s in history.weekly_scores
    ] == [(ADate.from_str("2026-06-15"), 6, 2)]
    assert [s.total_score for s in history.monthly_scores] == [6]
    assert [s.total_score for s in history.quarterly_scores] == [6]


async def test_days_too_long_ago_are_left_out(world: World) -> None:
    """Ninety days of days, a year of weeks."""
    await record(world, await a_task(world, difficulty=Difficulty.HARD))
    world.time.advance(days=100)

    history = await _history(world)

    assert history.daily_scores == []
    assert [s.total_score for s in history.weekly_scores] == [5]
    assert [s.total_score for s in history.monthly_scores] == [5]
    assert [s.total_score for s in history.quarterly_scores] == [5]
