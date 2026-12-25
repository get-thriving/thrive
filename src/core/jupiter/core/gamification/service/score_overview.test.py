"""Tests for the overview of the scores of a user."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.gamification.service.score_overview import ScoreOverviewService
from jupiter.core.gamification.testing.builders import a_task, record
from jupiter.core.gamification.user_score_overview import (
    UserScore,
    UserScoreOverview,
)
from jupiter.core.testing.world import World


@pytest.fixture(autouse=True)
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice never give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 99
    )


async def _overview(world: World) -> UserScoreOverview:
    user = await world.user()
    async with world.uow() as uow:
        return await ScoreOverviewService().do_it(
            uow, user, world.time.get_current_time()
        )


async def test_with_nothing_scored_everything_is_nothing(world: World) -> None:
    """No stats and no bests yet."""
    overview = await _overview(world)

    for name in overview.__dataclass_fields__:
        assert getattr(overview, name) == UserScore.new(), name


async def test_is_what_was_recorded(world: World) -> None:
    """Every score and every best."""
    await record(world, await a_task(world))
    result = await record(world, await a_task(world, difficulty=Difficulty.HARD))
    assert result is not None

    assert await _overview(world) == result.score_overview


async def test_the_scores_of_past_periods_are_not_counted(world: World) -> None:
    """The bests are."""
    await record(world, await a_task(world, difficulty=Difficulty.HARD))
    world.time.advance(days=1)

    overview = await _overview(world)

    five = UserScore(total_score=5, inbox_task_cnt=1, big_plan_cnt=0)
    assert overview.daily_score == UserScore.new()
    assert overview.weekly_score == five
    assert overview.best_quarterly_daily_score == five
    assert overview.lifetime_score == five
