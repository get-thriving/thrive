"""Tests for the Sqlite repository of Google accounts."""

from jupiter.core.auth.sub.google.impl.sqlite_repository import (
    SqliteAuthGoogleRepository,
)
from jupiter.core.auth.testing import google_repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await google_repository_checks.repository_is(
        sqlite_world, SqliteAuthGoogleRepository
    )


async def test_a_record_is_found_by_its_subject(sqlite_world: World) -> None:
    """Which is how Google names the account that signed in."""
    await google_repository_checks.a_record_is_found_by_its_subject(sqlite_world)


async def test_an_unknown_subject_is_not_found(sqlite_world: World) -> None:
    """With the error of the Google records."""
    await google_repository_checks.an_unknown_subject_is_not_found(sqlite_world)


async def test_all_records_are_found_across_users(sqlite_world: World) -> None:
    """For the daily sync, which goes through every one."""
    await google_repository_checks.all_records_are_found_across_users(sqlite_world)
