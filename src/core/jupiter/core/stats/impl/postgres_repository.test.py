"""Tests for the Postgres based stats log entry repository."""

from jupiter.core.stats.impl.postgres_repository import PostgresStatsLogEntryRepository
from jupiter.core.stats.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(
        postgres_world, PostgresStatsLogEntryRepository
    )


async def test_the_last_entries_come_newest_first(postgres_world: World) -> None:
    """As many as asked for."""
    await repository_checks.the_last_entries_come_newest_first(postgres_world)


async def test_the_limit_is_bounded(postgres_world: World) -> None:
    """From none to a thousand."""
    await repository_checks.the_limit_is_bounded(postgres_world)


async def test_entries_made_at_once_come_newest_first(postgres_world: World) -> None:
    """By when they were made."""
    await repository_checks.entries_made_at_once_come_newest_first(postgres_world)
