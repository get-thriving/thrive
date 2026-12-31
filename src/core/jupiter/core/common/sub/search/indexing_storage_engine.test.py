"""Tests for the storage of what search has indexed, whichever backend keeps it."""

import pytest
from jupiter.core.common.sub.search.impl.postgres.indexing_storage_engine import (
    PostgresSearchIndexingStorageEngine,
    PostgresSearchIndexingUnitOfWork,
)
from jupiter.core.common.sub.search.impl.sqlite.indexing_storage_engine import (
    SqliteSearchIndexingStorageEngine,
    SqliteSearchIndexingUnitOfWork,
)
from jupiter.core.common.sub.search.indexing_storage_engine import (
    SearchIndexingStorageEngine,
    SearchIndexingUnitOfWork,
)


def test_a_unit_of_work_hands_out_the_records_and_the_queue() -> None:
    """Of where entities are in the index, and of the mutations to index."""
    assert SearchIndexingUnitOfWork.__abstractmethods__ == {
        "search_entity_indexing_record_repository",
        "search_mutation_log_record_repository",
    }


@pytest.mark.parametrize(
    ("engine", "unit_of_work"),
    [
        (SqliteSearchIndexingStorageEngine, SqliteSearchIndexingUnitOfWork),
        (PostgresSearchIndexingStorageEngine, PostgresSearchIndexingUnitOfWork),
    ],
)
def test_every_backend_has_both(engine: type, unit_of_work: type) -> None:
    """With nothing left abstract."""
    assert issubclass(engine, SearchIndexingStorageEngine)
    assert issubclass(unit_of_work, SearchIndexingUnitOfWork)
    assert not engine.__abstractmethods__
    assert not unit_of_work.__abstractmethods__
