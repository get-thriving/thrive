"""Tests for the Sqlite based gamification repositories."""

from jupiter.core.gamification.impl.sqlite_repository import (
    SqliteScoreLogEntryRepository,
    SqliteScoreLogRepository,
    SqliteScorePeriodBestRepository,
    SqliteScoreStatsRepository,
    SqliteStreakDayRepository,
    SqliteStreakStatsRepository,
)
from jupiter.core.gamification.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteScoreLogRepository,
        SqliteScoreLogEntryRepository,
        SqliteScoreStatsRepository,
        SqliteScorePeriodBestRepository,
        SqliteStreakDayRepository,
        SqliteStreakStatsRepository,
    )


async def test_stats_are_kept_by_their_key(sqlite_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.stats_are_kept_by_their_key(sqlite_world)


async def test_stats_are_found_by_log(sqlite_world: World) -> None:
    """For one log or several."""
    await repository_checks.stats_are_found_by_log(sqlite_world)


async def test_stats_are_found_in_a_time_range(sqlite_world: World) -> None:
    """Of one period, between two days."""
    await repository_checks.stats_are_found_in_a_time_range(sqlite_world)


async def test_stats_are_found_by_their_keys(sqlite_world: World) -> None:
    """All at once."""
    await repository_checks.stats_are_found_by_their_keys(sqlite_world)


async def test_stats_are_upserted(sqlite_world: World) -> None:
    """Made or changed in one go."""
    await repository_checks.stats_are_upserted(sqlite_world)


async def test_bests_are_kept_by_their_key(sqlite_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.bests_are_kept_by_their_key(sqlite_world)


async def test_bests_are_found_by_log_and_by_key(sqlite_world: World) -> None:
    """The sub period is part of the key."""
    await repository_checks.bests_are_found_by_log_and_by_key(sqlite_world)


async def test_bests_are_upserted(sqlite_world: World) -> None:
    """Made or changed in one go."""
    await repository_checks.bests_are_upserted(sqlite_world)


async def test_streak_days_are_kept_by_their_key(sqlite_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.streak_days_are_kept_by_their_key(sqlite_world)


async def test_streak_days_are_found_by_log_and_dates(sqlite_world: World) -> None:
    """For one log or several, or between two days of one."""
    await repository_checks.streak_days_are_found_by_log_and_dates(sqlite_world)


async def test_streak_days_are_upserted(sqlite_world: World) -> None:
    """Made or changed in one go, and none is fine."""
    await repository_checks.streak_days_are_upserted(sqlite_world)


async def test_streak_stats_are_kept_by_their_key(sqlite_world: World) -> None:
    """Made once, saved, removed, with and without runs."""
    await repository_checks.streak_stats_are_kept_by_their_key(sqlite_world)


async def test_streak_stats_are_upserted_and_found_by_log(sqlite_world: World) -> None:
    """Made or changed in one go, for one log or several."""
    await repository_checks.streak_stats_are_upserted_and_found_by_log(sqlite_world)
