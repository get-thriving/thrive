"""Tests for a row of the CRM map."""

from jupiter.core.apps.crm.entity_indexing_record import CRM_USER_ENTITY_TYPE
from jupiter.core.apps.crm.root import THE_CRM_DOMAIN_REF_ID
from jupiter.core.apps.crm.testing.builders import a_record
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_row_is_keyed_by_domain_type_and_entity() -> None:
    """What it was told about the CRM's copy is not part of it."""
    first = a_record(EntityId("7"), at=DEFAULT_TEST_TIME, object_id="crm-1")
    second = a_record(EntityId("7"), at=DEFAULT_TEST_TIME, object_id="crm-2")

    assert first.raw_key == (THE_CRM_DOMAIN_REF_ID, CRM_USER_ENTITY_TYPE, EntityId("7"))
    assert first.raw_key == second.raw_key
    assert first.raw_key != a_record(EntityId("8"), at=DEFAULT_TEST_TIME).raw_key
