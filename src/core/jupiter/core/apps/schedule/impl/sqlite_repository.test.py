"""Tests for the Sqlite based schedule repositories."""

import pytest
from jupiter.core.apps.schedule.impl.sqlite_repository import (
    SqliteScheduleExportRepository,
    SqliteScheduleExternalSyncLogEntryRepository,
    SqliteScheduleStreamRepository,
)
from jupiter.core.apps.schedule.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteScheduleExternalSyncLogEntryRepository,
        SqliteScheduleExportRepository,
        SqliteScheduleStreamRepository,
    )


async def test_the_last_sync_log_entries_are_found_newest_first(
    sqlite_world: World,
) -> None:
    """As many as asked for, of that log alone."""
    await repository_checks.the_last_sync_log_entries_are_found_newest_first(
        sqlite_world
    )


async def test_a_limit_out_of_bounds_is_refused(sqlite_world: World) -> None:
    """Below none or above a thousand."""
    await repository_checks.a_limit_out_of_bounds_is_refused(sqlite_world)


async def test_an_export_is_loaded_by_its_public_id(sqlite_world: World) -> None:
    """An archived one only when asked for, an unknown one never."""
    await repository_checks.an_export_is_loaded_by_its_public_id(sqlite_world)


async def test_streams_are_counted_by_source(
    sqlite_world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Archived ones only when asked for."""
    await repository_checks.streams_are_counted_by_source(sqlite_world, monkeypatch)
