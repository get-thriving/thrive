"""Tests for signing up with an invite."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from jupiter.core.admin.invite import Invite
from jupiter.core.admin.testing.fakes import (
    STAMPED,
    FakeInvitesUow,
    RecordingCreateLocalUserService,
    ctx_on_day,
    guest_use_case,
    let_seats_through,
    new_invite,
)
from jupiter.core.application.use_case import init_create_user_invite
from jupiter.core.application.use_case.init_create_user_invite import (
    InitCreateUserInviteArgs,
    InitCreateUserInviteUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


@pytest.fixture(autouse=True)
def _seats_are_not_in_play(monkeypatch: pytest.MonkeyPatch) -> None:
    let_seats_through(monkeypatch)


@pytest.fixture(autouse=True)
def _reset_service() -> None:
    RecordingCreateLocalUserService.reset()


def _sign_up_with_invite(
    uow: FakeInvitesUow, invite: Invite, email: str, days: float = 0
) -> Any:
    use_case = guest_use_case(InitCreateUserInviteUseCase, uow, days)
    context = SimpleNamespace(domain_context=ctx_on_day(days))
    args = InitCreateUserInviteArgs(
        invite_external_id=invite.external_id,
        user_email_address=EmailAddress(email),
        user_name=UserName("Bob"),
        auth_password=SimpleNamespace(),  # type: ignore[arg-type]
        auth_password_repeat=SimpleNamespace(),  # type: ignore[arg-type]
    )
    with patch.object(
        init_create_user_invite,
        "CreateLocalUserService",
        RecordingCreateLocalUserService,
    ):
        return asyncio.run(use_case._execute(SimpleNamespace(), context, args))


# Creating a user from an invite.
def test_creates_a_standard_user_and_uses_the_invite_up() -> None:
    """The invite is marked used by the new user."""
    invite = new_invite("10", "bob@example.com")
    uow = FakeInvitesUow([local_user("1", UserRole.ADMIN)], [invite])

    result = _sign_up_with_invite(uow, invite, "bob@example.com")

    assert RecordingCreateLocalUserService.created == [
        (UserRole.STANDARD, EmailAddress("bob@example.com"))
    ]
    assert result.auth_token_ext == STAMPED
    [stored] = uow.invites.invites
    assert stored.used_by_user_ref_id == EntityId("50")


def test_the_address_has_to_match_the_invite() -> None:
    """The invite is for one address."""
    invite = new_invite("10", "bob@example.com")
    uow = FakeInvitesUow([local_user("1", UserRole.ADMIN)], [invite])

    with pytest.raises(InputValidationError, match="different email address"):
        _sign_up_with_invite(uow, invite, "mallory@example.com")

    assert RecordingCreateLocalUserService.created == []
    assert uow.invites.invites[0].used_by_user_ref_id is None


@pytest.mark.parametrize("state", ["used", "revoked", "expired"])
def test_an_invite_that_is_not_pending_cannot_be_used(state: str) -> None:
    """Used, revoked and expired ones are refused, and nobody is created."""
    invite = new_invite("10", "bob@example.com")
    days = 0.0
    if state == "used":
        invite = invite.mark_used(ctx_on_day(), EntityId("5"))
    elif state == "revoked":
        invite = invite.mark_archived(ctx_on_day(), JupiterArchivalReason.ADMIN)
    else:
        days = 31
    uow = FakeInvitesUow([local_user("1", UserRole.ADMIN)], [invite])

    with pytest.raises(InputValidationError):
        _sign_up_with_invite(uow, invite, "bob@example.com", days)

    assert RecordingCreateLocalUserService.created == []
