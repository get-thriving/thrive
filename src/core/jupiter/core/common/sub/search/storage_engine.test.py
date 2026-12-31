"""Tests for the storage of the search index, whichever backend keeps it."""

import pytest
from jupiter.core.common.sub.search.impl.algolia.storage_engine import (
    AlgoliaSearchStorageEngine,
    AlgoliaSearchUnitOfWork,
)
from jupiter.core.common.sub.search.impl.postgres.storage_engine import (
    PostgresSearchStorageEngine,
    PostgresSearchUnitOfWork,
)
from jupiter.core.common.sub.search.impl.sqlite.storage_engine import (
    SqliteSearchStorageEngine,
    SqliteSearchUnitOfWork,
)
from jupiter.core.common.sub.search.storage_engine import (
    SearchStorageEngine,
    SearchUnitOfWork,
)


def test_a_unit_of_work_hands_out_the_search_index() -> None:
    """Only it."""
    assert SearchUnitOfWork.__abstractmethods__ == {"search_repository"}


def test_an_engine_opens_units_of_work_and_closes() -> None:
    """At the end of the program."""
    assert {"get_unit_of_work", "close"} <= SearchStorageEngine.__abstractmethods__


@pytest.mark.parametrize(
    ("engine", "unit_of_work"),
    [
        (SqliteSearchStorageEngine, SqliteSearchUnitOfWork),
        (PostgresSearchStorageEngine, PostgresSearchUnitOfWork),
        (AlgoliaSearchStorageEngine, AlgoliaSearchUnitOfWork),
    ],
)
def test_every_backend_has_both(engine: type, unit_of_work: type) -> None:
    """With nothing left abstract."""
    assert issubclass(engine, SearchStorageEngine)
    assert issubclass(unit_of_work, SearchUnitOfWork)
    assert not engine.__abstractmethods__
    assert not unit_of_work.__abstractmethods__
