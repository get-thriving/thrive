"""Tests for where a mutation is in the search indexing queue."""

from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus


def test_a_mutation_is_unindexed_processing_indexed_or_in_error() -> None:
    assert [status.value for status in SearchMutationLogStatus] == [
        "unindexed",
        "processing",
        "indexed",
        "error",
    ]
