"""Tests for an admin taking an invite back."""

import asyncio
from types import SimpleNamespace

import pytest
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.testing.fakes import (
    FakeInvitesUow,
    ctx_on_day,
    invite_mutation_context,
    new_invite,
)
from jupiter.core.admin.use_case.revoke_invite import (
    AdminRevokeInviteArgs,
    AdminRevokeInviteUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _revoke(admin: User, uow: FakeInvitesUow, ref_id: str, days: float = 0) -> None:
    use_case = bare_use_case(AdminRevokeInviteUseCase)
    asyncio.run(
        use_case._perform_transactional_mutation(
            uow,
            SimpleNamespace(),
            invite_mutation_context(admin, days),
            AdminRevokeInviteArgs(ref_id=EntityId(ref_id)),
        )
    )


# Revoking an invite.
def test_revokes_a_pending_invite() -> None:
    """It is archived by the admin, and the link no longer works."""
    admin = local_user("1", UserRole.ADMIN)
    uow = FakeInvitesUow([admin], [new_invite("10")])

    _revoke(admin, uow, "10")

    [stored] = uow.invites.invites
    assert stored.archived
    assert stored.archival_reason == JupiterArchivalReason.ADMIN.value
    assert stored.status_at(ctx_on_day().action_timestamp) == InviteStatus.REVOKED


@pytest.mark.parametrize("state", ["used", "revoked", "expired"])
def test_refuses_an_invite_that_is_not_pending(state: str) -> None:
    """Only one that can still be used is worth taking back."""
    admin = local_user("1", UserRole.ADMIN)
    invite = new_invite("10")
    days = 0.0
    if state == "used":
        invite = invite.mark_used(ctx_on_day(), EntityId("5"))
    elif state == "revoked":
        invite = invite.mark_archived(ctx_on_day(), JupiterArchivalReason.ADMIN)
    else:
        days = 31
    uow = FakeInvitesUow([admin], [invite])

    with pytest.raises(InputValidationError, match=state):
        _revoke(admin, uow, "10", days)
