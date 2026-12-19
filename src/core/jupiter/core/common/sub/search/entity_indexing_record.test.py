"""Tests for the record of where an entity is in the search index."""

from jupiter.core.common.sub.search.entity_indexing_record import (
    SearchEntityIndexingRecord,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import ParentLink
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_record_is_keyed_by_domain_type_and_entity() -> None:
    """There is one for each entity indexed."""
    record = SearchEntityIndexingRecord(
        created_time=DEFAULT_TEST_TIME,
        last_modified_time=DEFAULT_TEST_TIME,
        search_domain=ParentLink(EntityId("3")),
        entity_type="TodoTask",
        entity_ref_id=EntityId("9"),
        object_id="TodoTask:9",
        index_method_version=6,
    )

    assert record.raw_key == (EntityId("3"), "TodoTask", EntityId("9"))
