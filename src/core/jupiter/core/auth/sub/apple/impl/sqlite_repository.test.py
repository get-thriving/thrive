"""Tests for the Sqlite repository of Apple accounts."""

from jupiter.core.auth.sub.apple.impl.sqlite_repository import SqliteAuthAppleRepository
from jupiter.core.auth.testing import apple_repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await apple_repository_checks.repository_is(sqlite_world, SqliteAuthAppleRepository)


async def test_a_record_is_found_by_its_subject(sqlite_world: World) -> None:
    """Which is how Apple names the account that signed in."""
    await apple_repository_checks.a_record_is_found_by_its_subject(sqlite_world)


async def test_an_unknown_subject_is_not_found(sqlite_world: World) -> None:
    """With the error of the Apple records."""
    await apple_repository_checks.an_unknown_subject_is_not_found(sqlite_world)


async def test_all_records_are_found_across_users(sqlite_world: World) -> None:
    """For the daily sync, which goes through every one."""
    await apple_repository_checks.all_records_are_found_across_users(sqlite_world)
