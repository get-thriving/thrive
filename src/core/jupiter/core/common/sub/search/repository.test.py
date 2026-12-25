"""Tests for what a search index does, whichever backend keeps it."""

import pytest
from jupiter.core.common.sub.search.impl.algolia.repository import (
    AlgoliaSearchRepository,
)
from jupiter.core.common.sub.search.impl.postgres.repository import (
    PostgresSearchRepository,
)
from jupiter.core.common.sub.search.impl.sqlite.repository import SqliteSearchRepository
from jupiter.core.common.sub.search.repository import SearchRepository


def test_a_search_index_adds_changes_removes_and_searches() -> None:
    """Each backend says how."""
    assert SearchRepository.__abstractmethods__ == {
        "upsert",
        "update_visible_to",
        "remove",
        "remove_by_object_id",
        "drop",
        "search",
    }


@pytest.mark.parametrize(
    "backend",
    [SqliteSearchRepository, PostgresSearchRepository, AlgoliaSearchRepository],
)
def test_every_backend_does_all_of_it(backend: type) -> None:
    """None is left abstract."""
    assert issubclass(backend, SearchRepository)
    assert not backend.__abstractmethods__
