"""Tests for the Postgres based schedule repositories."""

import pytest
from jupiter.core.apps.schedule.impl.postgres_repository import (
    PostgresScheduleExportRepository,
    PostgresScheduleExternalSyncLogEntryRepository,
    PostgresScheduleStreamRepository,
)
from jupiter.core.apps.schedule.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresScheduleExternalSyncLogEntryRepository,
        PostgresScheduleExportRepository,
        PostgresScheduleStreamRepository,
    )


async def test_the_last_sync_log_entries_are_found_newest_first(
    postgres_world: World,
) -> None:
    """As many as asked for, of that log alone."""
    await repository_checks.the_last_sync_log_entries_are_found_newest_first(
        postgres_world
    )


async def test_a_limit_out_of_bounds_is_refused(postgres_world: World) -> None:
    """Below none or above a thousand."""
    await repository_checks.a_limit_out_of_bounds_is_refused(postgres_world)


async def test_an_export_is_loaded_by_its_public_id(postgres_world: World) -> None:
    """An archived one only when asked for, an unknown one never."""
    await repository_checks.an_export_is_loaded_by_its_public_id(postgres_world)


async def test_streams_are_counted_by_source(
    postgres_world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Archived ones only when asked for."""
    await repository_checks.streams_are_counted_by_source(postgres_world, monkeypatch)
