"""Tests for the storage of the CRM map."""

from jupiter.core.apps.crm.entity_indexing_record import (
    CRMEntityIndexingRecordRepository,
)
from jupiter.core.apps.crm.indexing_storage_engine import (
    CRMIndexingStorageEngine,
    CRMIndexingUnitOfWork,
)
from jupiter.core.testing.world import World


async def test_a_unit_of_work_gives_the_map_repository(world: World) -> None:
    """Whichever the backend."""
    storage = world.ports.crm_indexing_storage_engine

    async with storage.get_unit_of_work() as iuow:
        assert isinstance(iuow, CRMIndexingUnitOfWork)
        repository = iuow.crm_entity_indexing_record_repository

    assert isinstance(storage, CRMIndexingStorageEngine)
    assert isinstance(repository, CRMEntityIndexingRecordRepository)
