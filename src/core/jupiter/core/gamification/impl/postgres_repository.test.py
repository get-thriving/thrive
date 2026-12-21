"""Tests for the Postgres based gamification repositories."""

from jupiter.core.gamification.impl.postgres_repository import (
    PostgresScoreLogEntryRepository,
    PostgresScoreLogRepository,
    PostgresScorePeriodBestRepository,
    PostgresScoreStatsRepository,
)
from jupiter.core.gamification.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresScoreLogRepository,
        PostgresScoreLogEntryRepository,
        PostgresScoreStatsRepository,
        PostgresScorePeriodBestRepository,
    )


async def test_stats_are_kept_by_their_key(postgres_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.stats_are_kept_by_their_key(postgres_world)


async def test_stats_are_found_by_log(postgres_world: World) -> None:
    """For one log or several."""
    await repository_checks.stats_are_found_by_log(postgres_world)


async def test_stats_are_found_in_a_time_range(postgres_world: World) -> None:
    """Of one period, between two days."""
    await repository_checks.stats_are_found_in_a_time_range(postgres_world)


async def test_stats_are_found_by_their_keys(postgres_world: World) -> None:
    """All at once."""
    await repository_checks.stats_are_found_by_their_keys(postgres_world)


async def test_stats_are_upserted(postgres_world: World) -> None:
    """Made or changed in one go."""
    await repository_checks.stats_are_upserted(postgres_world)


async def test_bests_are_kept_by_their_key(postgres_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.bests_are_kept_by_their_key(postgres_world)


async def test_bests_are_found_by_log_and_by_key(postgres_world: World) -> None:
    """The sub period is part of the key."""
    await repository_checks.bests_are_found_by_log_and_by_key(postgres_world)


async def test_bests_are_upserted(postgres_world: World) -> None:
    """Made or changed in one go."""
    await repository_checks.bests_are_upserted(postgres_world)
