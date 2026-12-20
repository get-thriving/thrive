"""Builders for the CRM sync, in a `World`."""

from jupiter.core.apps.crm.crm import CrmDeploymentContext
from jupiter.core.apps.crm.entity_indexing_record import (
    CRM_USER_ENTITY_TYPE,
    CRMEntityIndexingRecord,
)
from jupiter.core.apps.crm.root import THE_CRM_DOMAIN_REF_ID
from jupiter.core.apps.crm.service.entity_index import INDEX_METHOD_VERSION
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import ParentLink


def deployment_of(world: World) -> CrmDeploymentContext:
    """Where the world says it runs, as the CRM is told."""
    return CrmDeploymentContext(
        universe=world.global_properties.universe,
        env=world.global_properties.env,
        instance=world.global_properties.instance,
    )


def a_record(
    entity_ref_id: EntityId,
    *,
    at: Timestamp,
    changed_at: Timestamp | None = None,
    object_id: str = "crm-1",
    revision: int = 1,
    index_method_version: int = INDEX_METHOD_VERSION,
    entity_type: str = CRM_USER_ENTITY_TYPE,
) -> CRMEntityIndexingRecord:
    """A row of the CRM map for an entity, made at a time and changed then or later."""
    return CRMEntityIndexingRecord(
        created_time=at,
        last_modified_time=changed_at or at,
        crm_domain=ParentLink(THE_CRM_DOMAIN_REF_ID),
        entity_type=entity_type,
        entity_ref_id=entity_ref_id,
        object_id=object_id,
        revision=revision,
        index_method_version=index_method_version,
    )


async def store_record(world: World, record: CRMEntityIndexingRecord) -> None:
    """Put a row in the CRM map, as is."""
    async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
        await iuow.crm_entity_indexing_record_repository.upsert(record)


async def records_of(world: World) -> dict[EntityId, CRMEntityIndexingRecord]:
    """The rows of the CRM map for users, by user."""
    async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
        rows = await iuow.crm_entity_indexing_record_repository.find_all_for_crm_domain_entity_type(
            THE_CRM_DOMAIN_REF_ID, CRM_USER_ENTITY_TYPE
        )
    return {row.entity_ref_id: row for row in rows}
