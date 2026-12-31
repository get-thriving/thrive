"""Tests for what the page where an invite is taken up gets."""

import asyncio
from types import SimpleNamespace
from typing import Any

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.testing.fakes import FakeInvitesUow, guest_use_case, new_invite
from jupiter.core.application.use_case.init_load_user_invite import (
    InitLoadUserInviteArgs,
    InitLoadUserInviteUseCase,
)
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user


def _load_invite_for_sign_up(
    uow: FakeInvitesUow, invite: Invite, days: float = 0
) -> Any:
    use_case = guest_use_case(InitLoadUserInviteUseCase, uow, days)
    # The inviter is found through the admin domain the invite sits under.
    uow.users.users.append(local_user("1", UserRole.ADMIN, name="Ada"))
    return asyncio.run(
        use_case._execute(
            SimpleNamespace(),
            InitLoadUserInviteArgs(invite_external_id=invite.external_id),
        )
    )


# What the page where an invite is taken up gets.
def test_gives_who_invited_and_the_address() -> None:
    """The page says who invited, and for which address."""
    invite = new_invite("10", "bob@example.com")

    result = _load_invite_for_sign_up(FakeInvitesUow([], [invite]), invite)

    assert result.status == InviteStatus.PENDING
    assert str(result.email_address) == "bob@example.com"
    assert str(result.invited_by_name) == "Ada"


def test_gives_the_note_of_the_invite() -> None:
    """The note the admin left is for the one invited too."""
    with_note = new_invite("10", "bob@example.com", note="Welcome, from the club")
    without_note = new_invite("11", "eve@example.com")

    result = _load_invite_for_sign_up(
        FakeInvitesUow([], [with_note, without_note]), with_note
    )
    result_without = _load_invite_for_sign_up(
        FakeInvitesUow([], [with_note, without_note]), without_note
    )

    assert result.note == InviteNote("Welcome, from the club")
    assert result_without.note is None


def test_gives_why_it_cannot_be_used() -> None:
    """The status says an expired invite is expired."""
    invite = new_invite("10", "bob@example.com")

    result = _load_invite_for_sign_up(FakeInvitesUow([], [invite]), invite, days=31)

    assert result.status == InviteStatus.EXPIRED
