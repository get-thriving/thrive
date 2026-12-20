"""Tests for the service that syncs a user to the CRM."""

import pytest
from jupiter.core.apps.crm.entity_indexing_record import FIRST_CRM_REVISION
from jupiter.core.apps.crm.root import THE_CRM_DOMAIN_REF_ID
from jupiter.core.apps.crm.service.entity_index import (
    INDEX_METHOD_VERSION,
    CRMEntityIndexService,
)
from jupiter.core.apps.crm.testing.builders import (
    a_record,
    deployment_of,
    records_of,
    store_record,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def _service(world: World) -> CRMEntityIndexService:
    return CRMEntityIndexService(world.ports, world.time, deployment_of(world))


async def test_a_user_is_sent_to_the_crm_and_mapped(world: World) -> None:
    """The row says what the CRM calls them, and when they were sent."""
    object_id = await _service(world).index(THE_CRM_DOMAIN_REF_ID, world.user_ref_id)

    assert object_id == str(world.user_ref_id)
    assert [user.ref_id for user in world.crm.upserted] == [world.user_ref_id]
    record = (await records_of(world))[world.user_ref_id]
    assert record.object_id == object_id
    assert record.revision == FIRST_CRM_REVISION
    assert record.index_method_version == INDEX_METHOD_VERSION
    assert record.created_time == world.time.get_current_time()
    assert record.last_modified_time == world.time.get_current_time()


async def test_a_user_sent_before_keeps_their_row(world: World) -> None:
    """The CRM is told about the row, and it is brought up to date."""
    made = world.time.get_current_time()
    await store_record(
        world,
        a_record(world.user_ref_id, at=made, revision=3, index_method_version=1),
    )
    world.time.advance(days=1)

    await _service(world).index(THE_CRM_DOMAIN_REF_ID, world.user_ref_id)

    record = (await records_of(world))[world.user_ref_id]
    assert record.created_time == made
    assert record.last_modified_time == world.time.get_current_time()
    assert record.revision == 3
    assert record.index_method_version == INDEX_METHOD_VERSION


async def test_another_domain_is_refused(world: World) -> None:
    """There is only the one."""
    with pytest.raises(ValueError, match="not the singleton domain"):
        await _service(world).index(EntityId("2"), world.user_ref_id)

    assert world.crm.upserted == []


async def test_a_removed_user_leaves_the_crm_and_the_map(world: World) -> None:
    """Whether or not they are still in the domain."""
    record = a_record(EntityId("42"), at=world.time.get_current_time())
    await store_record(world, record)

    await _service(world).remove(
        crm_domain_ref_id=THE_CRM_DOMAIN_REF_ID, entity_ref_id=EntityId("42")
    )

    assert world.crm.removed == [record]
    assert await records_of(world) == {}


async def test_a_user_never_sent_is_not_removed(world: World) -> None:
    """The CRM is not asked about them."""
    await _service(world).remove(
        crm_domain_ref_id=THE_CRM_DOMAIN_REF_ID, entity_ref_id=EntityId("42")
    )

    assert world.crm.removed == []
