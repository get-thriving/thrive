"""Tests for the Postgres search indexing storage engine."""

from jupiter.core.common.sub.search.impl.postgres.entity_indexing_record_repository import (
    PostgresSearchEntityIndexingRecordRepository,
)
from jupiter.core.common.sub.search.impl.postgres.indexing_storage_engine import (
    PostgresSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.postgres.mutation_log_record_repository import (
    PostgresSearchMutationLogRecordRepository,
)
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


async def test_the_indexing_engine_is(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.the_indexing_engine_is(
        postgres_world,
        PostgresSearchIndexingStorageEngine,
        PostgresSearchEntityIndexingRecordRepository,
        PostgresSearchMutationLogRecordRepository,
    )


async def test_the_indexing_engine_works_after_reading_the_schema(
    postgres_world: World,
) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_indexing_engine_works_after_reading_the_schema(
        postgres_world
    )
