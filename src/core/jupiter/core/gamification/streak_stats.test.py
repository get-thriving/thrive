"""Tests for the stats of a streak."""

from jupiter.core.common.streak_run import StreakRun
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_stats import StreakStats
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def _stats(runs: list[StreakRun]) -> StreakStats:
    return StreakStats.new_streak_stats(
        make_domain_context(), EntityId("3"), StreakKind.ANY_HABIT, runs
    )


def test_keeps_the_last_and_the_best_run() -> None:
    """Which can be different ones."""
    best = StreakRun(3, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-03"))
    last = StreakRun(1, ADate.from_str("2026-06-05"), ADate.from_str("2026-06-05"))

    stats = _stats([best, last])

    assert (stats.last_run, stats.best_run) == (last, best)
    assert stats.raw_key == stats.key == (EntityId("3"), StreakKind.ANY_HABIT)


def test_there_are_none_with_no_runs() -> None:
    """Neither the last nor the best."""
    stats = _stats([])

    assert (stats.last_run, stats.best_run) == (None, None)
