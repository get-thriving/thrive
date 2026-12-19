"""Tests for a mutation waiting in the search indexing queue."""

from jupiter.core.common.sub.search.mutation_log_record import SearchMutationLogRecord
from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.entity import ParentLink
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_new_record_is_unindexed_and_keyed_by_its_mutation() -> None:
    mutation_id = MutationId.new()

    record = SearchMutationLogRecord.new_unindexed(
        make_domain_context(), EntityId("3"), mutation_id
    )

    assert record.search_domain == ParentLink(EntityId("3"))
    assert record.status == SearchMutationLogStatus.UNINDEXED
    assert record.raw_key == mutation_id
    assert record.created_time == DEFAULT_TEST_TIME
    assert record.last_modified_time == DEFAULT_TEST_TIME
