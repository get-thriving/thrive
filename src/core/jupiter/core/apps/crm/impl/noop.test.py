"""Tests for the CRM that does nothing."""

from jupiter.core.apps.crm.entity_indexing_record import FIRST_CRM_REVISION
from jupiter.core.apps.crm.impl.noop import NoOpCRM
from jupiter.core.apps.crm.testing.builders import a_record, deployment_of
from jupiter.core.testing.world import World


async def test_a_new_user_gets_the_first_revision(world: World) -> None:
    """And their own id as the CRM's id."""
    crm = NoOpCRM(deployment_of(world))

    result = await crm.upsert_as_user(
        await world.user(), deployment=deployment_of(world)
    )

    assert result.object_id == str(world.user_ref_id)
    assert result.revision == FIRST_CRM_REVISION


async def test_a_known_user_keeps_their_revision(world: World) -> None:
    """Nothing changes in a CRM that is not there."""
    crm = NoOpCRM(deployment_of(world))
    record = a_record(world.user_ref_id, at=world.time.get_current_time(), revision=4)

    result = await crm.upsert_as_user(
        await world.user(), deployment=deployment_of(world), indexing_record=record
    )

    assert result.revision == 4


async def test_removing_and_closing_do_nothing(world: World) -> None:
    """And do not fail."""
    crm = NoOpCRM(deployment_of(world))

    await crm.remove_user(
        indexing_record=a_record(world.user_ref_id, at=world.time.get_current_time())
    )
    await crm.close()
