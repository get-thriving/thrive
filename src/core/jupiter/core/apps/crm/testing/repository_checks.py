"""What the CRM repositories and storage do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.crm.entity_indexing_record import CRM_USER_ENTITY_TYPE
from jupiter.core.apps.crm.impl.postgres.indexing_storage_engine import (
    PostgresCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.impl.sqlite.indexing_storage_engine import (
    SqliteCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.root import (
    THE_CRM_DOMAIN_REF_ID,
    CRMDomain,
    CRMDomainNotFoundError,
    CRMDomainRepository,
)
from jupiter.core.apps.crm.testing.builders import a_record, records_of, store_record
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)


async def domain_repository_is(world: World, repository: type) -> None:
    """The storage hands out the CRM domain repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(CRMDomainRepository), repository)


async def the_crm_domain_is_loaded(world: World) -> None:
    """The one there is, which the migrations made."""
    async with world.uow() as uow:
        domain = await uow.get(CRMDomainRepository).load_the_crm_domain()

    assert domain.ref_id == THE_CRM_DOMAIN_REF_ID
    assert not domain.archived


async def an_archived_crm_domain_is_not_found(world: World) -> None:
    """There is none to sync with."""
    async with world.uow() as uow:
        domain = await uow.get(CRMDomainRepository).load_the_crm_domain()
        await uow.get_for(CRMDomain).save(
            domain.mark_archived(world.domain_context(), JupiterArchivalReason.ADMIN)
        )

    async with world.uow() as uow:
        with pytest.raises(CRMDomainNotFoundError):
            await uow.get(CRMDomainRepository).load_the_crm_domain()


async def storage_hands_out(
    world: World, engine: type, record_repository: type
) -> None:
    """The world's CRM storage is of the backend, and so is its repository."""
    storage = world.ports.crm_indexing_storage_engine
    assert isinstance(storage, engine)
    async with storage.get_unit_of_work() as iuow:
        assert isinstance(iuow.crm_entity_indexing_record_repository, record_repository)


async def the_engine_works_after_reading_the_schema(world: World) -> None:
    """Which it does when the program starts."""
    engine = world.ports.crm_indexing_storage_engine
    assert isinstance(
        engine, SqliteCRMIndexingStorageEngine | PostgresCRMIndexingStorageEngine
    )
    await engine.initialize()
    await store_record(world, a_record(EntityId("1"), at=world.time.get_current_time()))

    assert list(await records_of(world)) == [EntityId("1")]


async def what_a_unit_of_work_does_is_kept(world: World) -> None:
    """Once it ends well, and not when it fails."""
    at = world.time.get_current_time()
    await store_record(world, a_record(EntityId("1"), at=at))

    async def fail_after_storing() -> None:
        async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
            await iuow.crm_entity_indexing_record_repository.upsert(
                a_record(EntityId("2"), at=at)
            )
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await fail_after_storing()

    assert list(await records_of(world)) == [EntityId("1")]


async def a_record_is_created_loaded_saved_and_removed(world: World) -> None:
    """By its key: the domain, the type of entity and the entity."""
    at = world.time.get_current_time()
    record = a_record(EntityId("7"), at=at)
    world.time.advance(minutes=5)
    changed = a_record(
        EntityId("7"),
        at=at,
        changed_at=world.time.get_current_time(),
        object_id="crm-2",
        revision=2,
    )
    key = (THE_CRM_DOMAIN_REF_ID, CRM_USER_ENTITY_TYPE, EntityId("7"))

    async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
        repository = iuow.crm_entity_indexing_record_repository
        assert await repository.create(record) == record
        assert await repository.load_by_key_optional(key) == record
        assert await repository.save(changed) == changed
        loaded = await repository.load_optional(*key)
        await repository.remove(key)
        gone = await repository.load_by_key_optional(key)

    assert loaded == changed
    assert gone is None


async def a_record_is_created_once(world: World) -> None:
    """A second one with the same key is refused."""
    record = a_record(EntityId("7"), at=world.time.get_current_time())
    await store_record(world, record)

    with pytest.raises(RecordAlreadyExistsError):
        async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
            await iuow.crm_entity_indexing_record_repository.create(record)


async def a_missing_record_is_not_saved_or_removed(world: World) -> None:
    """There is nothing to change."""
    record = a_record(EntityId("7"), at=world.time.get_current_time())

    async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
        repository = iuow.crm_entity_indexing_record_repository
        with pytest.raises(RecordNotFoundError):
            await repository.save(record)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(
                (THE_CRM_DOMAIN_REF_ID, CRM_USER_ENTITY_TYPE, EntityId("7"))
            )


async def upserting_keeps_when_the_record_was_made(world: World) -> None:
    """And takes the rest from the new one."""
    at = world.time.get_current_time()
    await store_record(world, a_record(EntityId("7"), at=at))
    world.time.advance(days=1)
    later = world.time.get_current_time()

    await store_record(
        world,
        a_record(
            EntityId("7"),
            at=later,
            object_id="crm-2",
            revision=3,
            index_method_version=1,
        ),
    )

    stored = (await records_of(world))[EntityId("7")]
    assert stored.created_time == at
    assert stored.last_modified_time == later
    assert (stored.object_id, stored.revision, stored.index_method_version) == (
        "crm-2",
        3,
        1,
    )


async def records_are_found_by_domain_and_type(world: World) -> None:
    """All of a domain, or those of one type of entity, and removed all at once."""
    at = world.time.get_current_time()
    await store_record(world, a_record(EntityId("1"), at=at))
    await store_record(world, a_record(EntityId("2"), at=at))
    await store_record(world, a_record(EntityId("1"), at=at, entity_type="Workspace"))

    async with world.ports.crm_indexing_storage_engine.get_unit_of_work() as iuow:
        repository = iuow.crm_entity_indexing_record_repository
        all_of_domain = await repository.find_all(THE_CRM_DOMAIN_REF_ID)
        all_of_domains = await repository.find_all([THE_CRM_DOMAIN_REF_ID])
        users = await repository.find_all_for_crm_domain_entity_type(
            THE_CRM_DOMAIN_REF_ID, CRM_USER_ENTITY_TYPE
        )
        other_domain = await repository.find_all(EntityId("2"))
        await repository.remove_all_for_crm_domain(THE_CRM_DOMAIN_REF_ID)
        after = await repository.find_all(THE_CRM_DOMAIN_REF_ID)

    assert len(all_of_domain) == 3
    assert {r.raw_key for r in all_of_domains} == {r.raw_key for r in all_of_domain}
    assert sorted(str(r.entity_ref_id) for r in users) == ["1", "2"]
    assert other_domain == []
    assert after == []
