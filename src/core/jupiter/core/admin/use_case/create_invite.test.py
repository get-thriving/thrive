"""Tests for an admin inviting someone."""

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.testing.fakes import (
    FakeInvitesUow,
    ctx_on_day,
    invite_mutation_context,
    let_seats_through,
    new_invite,
)
from jupiter.core.admin.use_case.create_invite import (
    AdminCreateInviteArgs,
    AdminCreateInviteUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.testing.sqlite_world import (
    LicensingWorld,
    context_at,
    days,
    licensing_mutation_context,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


@pytest.fixture()
def _seats_are_not_in_play(monkeypatch: pytest.MonkeyPatch) -> None:
    """The license has room for everyone: the seats have tests of their own."""
    let_seats_through(monkeypatch)


def _create(
    admin: User,
    uow: FakeInvitesUow,
    email: str,
    note: str | None = None,
    days: float = 0,
) -> Any:
    use_case = bare_use_case(AdminCreateInviteUseCase)
    return asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            invite_mutation_context(admin, days),
            AdminCreateInviteArgs(
                email_address=EmailAddress(email),
                note=InviteNote(note) if note else None,
            ),
        )
    )


# Creating an invite.
@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_creates_a_pending_invite_with_a_note() -> None:
    """It is for the address, from the admin, with the note."""
    admin = local_user("1", UserRole.ADMIN)
    uow = FakeInvitesUow([admin], [])

    result = _create(admin, uow, "bob@example.com", note="Bob from the club")

    assert result.new_invite.status == InviteStatus.PENDING
    assert str(result.new_invite.email_address) == "bob@example.com"
    assert str(result.new_invite.note) == "Bob from the club"
    [stored] = uow.invites.invites
    assert stored.admin_domain.ref_id == EntityId(f"d{admin.ref_id}")
    assert stored.used_by_user_ref_id is None


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_each_invite_has_its_own_hard_to_guess_id() -> None:
    """The external id is a random GUID, not the ref id."""
    admin = local_user("1", UserRole.ADMIN)
    uow = FakeInvitesUow([admin], [])

    _create(admin, uow, "bob@example.com")
    _create(admin, uow, "carol@example.com")

    first, second = uow.invites.invites
    assert first.external_id != second.external_id
    assert str(first.external_id) != str(first.ref_id)
    assert len(str(first.external_id)) == 36


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_refuses_an_address_with_an_account() -> None:
    """Someone who is already here needs no invite."""
    admin = local_user("1", UserRole.ADMIN)
    member = local_user("2", name="Bob")
    uow = FakeInvitesUow([admin, member], [])

    with pytest.raises(InputValidationError, match="already has an account"):
        _create(admin, uow, str(member.email_address))


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_refuses_an_address_with_a_closed_account() -> None:
    """A closed account can't be used to sign up again."""
    admin = local_user("1", UserRole.ADMIN)
    closed = local_user("2", name="Bob").mark_archived(
        ctx_on_day(), JupiterArchivalReason.USER
    )
    uow = FakeInvitesUow([admin, closed], [])

    with pytest.raises(InputValidationError, match="was closed"):
        _create(admin, uow, str(closed.email_address))


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_refuses_a_second_pending_invite_for_an_address() -> None:
    """One live invite per address."""
    admin = local_user("1", UserRole.ADMIN)
    uow = FakeInvitesUow([admin], [new_invite(email="bob@example.com")])

    with pytest.raises(InputValidationError, match="pending invite"):
        _create(admin, uow, "bob@example.com")


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_another_admins_pending_invite_counts_too() -> None:
    """The invites of all admins are looked at, not only the ones under mine."""
    first = local_user("1", UserRole.ADMIN)
    second = local_user("2", UserRole.ADMIN, name="Grace")
    uow = FakeInvitesUow(
        [first, second], [new_invite(email="bob@example.com", invited_by="1")]
    )

    with pytest.raises(InputValidationError, match="pending invite"):
        _create(second, uow, "bob@example.com")


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_the_invite_sits_under_the_admin_domain_of_whoever_makes_it() -> None:
    """Two admins, each invite under its own maker's trunk."""
    first = local_user("1", UserRole.ADMIN)
    second = local_user("2", UserRole.ADMIN, name="Grace")
    uow = FakeInvitesUow([first, second], [])

    _create(first, uow, "bob@example.com")
    _create(second, uow, "carol@example.com")

    assert [invite.admin_domain.ref_id for invite in uow.invites.invites] == [
        EntityId("d1"),
        EntityId("d2"),
    ]


@pytest.mark.usefixtures("_seats_are_not_in_play")
def test_allows_a_new_invite_once_the_old_one_is_gone() -> None:
    """An expired, used or revoked invite doesn't stand in the way."""
    admin = local_user("1", UserRole.ADMIN)
    expired = new_invite("10", "bob@example.com")
    revoked = new_invite("11", "bob@example.com").mark_archived(
        ctx_on_day(), JupiterArchivalReason.ADMIN
    )
    uow = FakeInvitesUow([admin], [expired, revoked])

    result = _create(admin, uow, "bob@example.com", days=31)

    assert result.new_invite.status == InviteStatus.PENDING


# Inviting someone needs a seat for them.
def test_the_admin_use_case_refuses_the_invite_that_does_not_fit() -> None:
    """AdminCreateInvite checks the seats and says why, and stores nothing."""

    async def scenario(world_: LicensingWorld) -> tuple[str, int]:
        admin = await world_.user(30)
        await world_.admin_domains.create(
            AdminDomain.new_admin_domain(
                ctx=context_at(days(-30)), user_ref_id=admin.ref_id
            )
        )
        await world_.license(admin, seats=2)
        await world_.invite(admin, "one@example.com")
        use_case = licensing_use_case(AdminCreateInviteUseCase)
        message = ""
        try:
            await use_case._perform_transactional_mutation(
                world_.uow,
                SimpleNamespace(),
                licensing_mutation_context(admin),
                AdminCreateInviteArgs(
                    email_address=EmailAddress("two@example.com"), note=None
                ),
            )
        except InputValidationError as err:
            message = str(err)
        return message, len(await world_.invites.find_all_generic())

    message, stored = run_in_licensing_world(scenario)

    assert "All 2 seats" in message
    assert stored == 1
