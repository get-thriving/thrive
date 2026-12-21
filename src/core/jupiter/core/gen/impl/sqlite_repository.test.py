"""Tests for the Sqlite based task generation log entry repository."""

from jupiter.core.gen.impl.sqlite_repository import SqliteGenLogEntryRepository
from jupiter.core.gen.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteGenLogEntryRepository)


async def test_the_last_entries_come_newest_first(sqlite_world: World) -> None:
    """As many as asked for."""
    await repository_checks.the_last_entries_come_newest_first(sqlite_world)


async def test_the_limit_is_bounded(sqlite_world: World) -> None:
    """From none to a thousand."""
    await repository_checks.the_limit_is_bounded(sqlite_world)


async def test_entries_made_at_once_come_newest_first(sqlite_world: World) -> None:
    """By when they were made."""
    await repository_checks.entries_made_at_once_come_newest_first(sqlite_world)
