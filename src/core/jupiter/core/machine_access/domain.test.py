"""Tests for the machine access domain of a user."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_domain_belongs_to_a_user() -> None:
    """It hangs off the user it is made for."""
    domain = MachineAccessDomain.new_machine_access_domain(
        make_domain_context(DEFAULT_TEST_TIME), user_ref_id=EntityId("3")
    )

    assert domain.user.ref_id == EntityId("3")


async def test_every_user_gets_one_when_they_sign_up(world: World) -> None:
    """One each, not shared."""
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    async with world.uow() as uow:
        mine = await uow.get_for(MachineAccessDomain).load_by_parent(world.user_ref_id)
        theirs = await uow.get_for(MachineAccessDomain).load_by_parent(other_user)

    assert mine.ref_id != theirs.ref_id
    assert theirs.user.ref_id == other_user
