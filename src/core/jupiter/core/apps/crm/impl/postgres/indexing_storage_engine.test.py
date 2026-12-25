"""Tests for the Postgres based storage of the CRM map."""

from jupiter.core.apps.crm.impl.postgres.entity_indexing_record_repository import (
    PostgresCRMEntityIndexingRecordRepository,
)
from jupiter.core.apps.crm.impl.postgres.indexing_storage_engine import (
    PostgresCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_the_postgres_world_uses(postgres_world: World) -> None:
    """With the Postgres repository in its units of work."""
    await repository_checks.storage_hands_out(
        postgres_world,
        PostgresCRMIndexingStorageEngine,
        PostgresCRMEntityIndexingRecordRepository,
    )


async def test_what_a_unit_of_work_does_is_kept(postgres_world: World) -> None:
    """Once it ends well, and not when it fails."""
    await repository_checks.what_a_unit_of_work_does_is_kept(postgres_world)


async def test_it_works_after_reading_the_schema(postgres_world: World) -> None:
    """Which it does when the program starts."""
    await repository_checks.the_engine_works_after_reading_the_schema(postgres_world)
