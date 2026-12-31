"""Tests for the job that keeps the CRM in step with the users."""

import logging

import pytest
from jupiter.core.apps.crm.crm import CrmUpsertResult, CrmUserRejectedError
from jupiter.core.apps.crm.entity_indexing_record import CRMEntityIndexingRecord
from jupiter.core.apps.crm.service.entity_index import INDEX_METHOD_VERSION
from jupiter.core.apps.crm.testing.builders import a_record, records_of, store_record
from jupiter.core.apps.crm.use_case.crm_backfill_do_all import (
    CrmBackfillDoAllArgs,
    CrmBackfillDoAllUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId


async def _backfill(world: World) -> None:
    await world.execute(CrmBackfillDoAllUseCase, CrmBackfillDoAllArgs())


def _upserted(world: World) -> list[EntityId]:
    return [user.ref_id for user in world.crm.upserted]


async def test_users_not_in_the_crm_are_sent(world: World) -> None:
    """Each gets a row in the map."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"), name="Grace")

    await _backfill(world)

    assert sorted(_upserted(world)) == sorted([world.user_ref_id, grace])
    assert set(await records_of(world)) == {world.user_ref_id, grace}


async def test_users_already_up_to_date_are_left_alone(world: World) -> None:
    """Sent since they last changed, the way the sync does it now."""
    world.time.advance(minutes=1)
    await store_record(
        world, a_record(world.user_ref_id, at=world.time.get_current_time())
    )

    await _backfill(world)

    assert world.crm.upserted == []


async def test_users_who_changed_since_are_sent_again(world: World) -> None:
    """Their row was made before their last change."""
    user = await world.user()
    await store_record(
        world,
        a_record(world.user_ref_id, at=user.last_modified_time.subtract_minutes(1)),
    )

    await _backfill(world)

    assert _upserted(world) == [world.user_ref_id]


async def test_users_sent_the_old_way_are_sent_again(world: World) -> None:
    """When the way they are sent changes, everyone is sent again."""
    world.time.advance(minutes=1)
    await store_record(
        world,
        a_record(
            world.user_ref_id,
            at=world.time.get_current_time(),
            index_method_version=INDEX_METHOD_VERSION - 1,
        ),
    )

    await _backfill(world)

    assert _upserted(world) == [world.user_ref_id]
    assert (await records_of(world))[
        world.user_ref_id
    ].index_method_version == INDEX_METHOD_VERSION


async def test_rows_of_users_gone_are_removed(world: World) -> None:
    """From the CRM and the map."""
    gone = a_record(EntityId("42"), at=world.time.get_current_time())
    await store_record(world, gone)

    await _backfill(world)

    assert world.crm.removed == [gone]
    assert EntityId("42") not in await records_of(world)


async def test_a_user_the_crm_rejects_or_fails_on_does_not_stop_the_rest(
    world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """They are counted and skipped, and tried again on the next run."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"), name="Grace")
    linus, _ = await world.sign_up(EmailAddress("linus@example.com"), name="Linus")
    upsert = world.crm.upsert_as_user

    async def picky_upsert(user: User, **kwargs: object) -> CrmUpsertResult:
        if user.ref_id == grace:
            raise CrmUserRejectedError("Not an address the CRM takes")
        if user.ref_id == linus:
            raise RuntimeError("The CRM is down")
        return await upsert(user, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(world.crm, "upsert_as_user", picky_upsert)

    with caplog.at_level(logging.INFO):
        await _backfill(world)

    assert _upserted(world) == [world.user_ref_id]
    assert set(await records_of(world)) == {world.user_ref_id}
    assert "indexed=1 rejected=1 failed=1" in caplog.text


async def test_a_removal_that_fails_does_not_stop_the_rest(
    world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The row stays, to be tried again on the next run."""
    stuck = a_record(EntityId("42"), at=world.time.get_current_time())
    gone = a_record(EntityId("43"), at=world.time.get_current_time())
    await store_record(world, stuck)
    await store_record(world, gone)
    remove = world.crm.remove_user

    async def stubborn_remove(*, indexing_record: CRMEntityIndexingRecord) -> None:
        if indexing_record.entity_ref_id == EntityId("42"):
            raise RuntimeError("The CRM is down")
        await remove(indexing_record=indexing_record)

    monkeypatch.setattr(world.crm, "remove_user", stubborn_remove)

    with caplog.at_level(logging.INFO):
        await _backfill(world)

    records = await records_of(world)
    assert EntityId("42") in records
    assert EntityId("43") not in records
    assert "removed=1 remove_failed=1" in caplog.text
