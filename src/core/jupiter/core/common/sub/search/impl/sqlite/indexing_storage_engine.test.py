"""Tests for the Sqlite search indexing storage engine."""

from jupiter.core.common.sub.search.impl.sqlite.entity_indexing_record_repository import (
    SqliteSearchEntityIndexingRecordRepository,
)
from jupiter.core.common.sub.search.impl.sqlite.indexing_storage_engine import (
    SqliteSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.sqlite.mutation_log_record_repository import (
    SqliteSearchMutationLogRecordRepository,
)
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_the_indexing_engine_is(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.the_indexing_engine_is(
        sqlite_world,
        SqliteSearchIndexingStorageEngine,
        SqliteSearchEntityIndexingRecordRepository,
        SqliteSearchMutationLogRecordRepository,
    )


async def test_the_indexing_engine_works_after_reading_the_schema(
    sqlite_world: World,
) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_indexing_engine_works_after_reading_the_schema(
        sqlite_world
    )
