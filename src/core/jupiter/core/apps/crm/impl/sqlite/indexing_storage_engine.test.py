"""Tests for the Sqlite based storage of the CRM map."""

from jupiter.core.apps.crm.impl.sqlite.entity_indexing_record_repository import (
    SqliteCRMEntityIndexingRecordRepository,
)
from jupiter.core.apps.crm.impl.sqlite.indexing_storage_engine import (
    SqliteCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_the_sqlite_world_uses(sqlite_world: World) -> None:
    """With the Sqlite repository in its units of work."""
    await repository_checks.storage_hands_out(
        sqlite_world,
        SqliteCRMIndexingStorageEngine,
        SqliteCRMEntityIndexingRecordRepository,
    )


async def test_what_a_unit_of_work_does_is_kept(sqlite_world: World) -> None:
    """Once it ends well, and not when it fails."""
    await repository_checks.what_a_unit_of_work_does_is_kept(sqlite_world)


async def test_it_works_after_reading_the_schema(sqlite_world: World) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_engine_works_after_reading_the_schema(sqlite_world)
