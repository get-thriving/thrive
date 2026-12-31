"""Tests for an invite and where it is in its life."""

import pytest
from jupiter.core.admin.invite import INVITE_EXPIRES_IN_DAYS
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.testing.fakes import ctx_on_day, new_invite
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


# Where an invite is in its life.
def test_new_invite_is_pending_for_thirty_days() -> None:
    """It is good for 30 days, and expired from then on."""
    invite = new_invite()

    assert INVITE_EXPIRES_IN_DAYS == 30
    assert invite.status_at(ctx_on_day(29.9).action_timestamp) == InviteStatus.PENDING
    assert invite.status_at(ctx_on_day(30).action_timestamp) == InviteStatus.EXPIRED


def test_used_invite_stays_used_after_it_expires() -> None:
    """Used is what it is, however long ago."""
    invite = new_invite().mark_used(ctx_on_day(1), EntityId("5"))

    assert invite.status_at(ctx_on_day(1).action_timestamp) == InviteStatus.USED
    assert invite.status_at(ctx_on_day(90).action_timestamp) == InviteStatus.USED


def test_archived_invite_is_revoked() -> None:
    """Archiving one is revoking it."""
    invite = new_invite().mark_archived(ctx_on_day(1), JupiterArchivalReason.ADMIN)

    assert invite.status_at(ctx_on_day(1).action_timestamp) == InviteStatus.REVOKED


@pytest.mark.parametrize(
    ("days", "revoked", "used", "message"),
    [
        (31, False, False, "expired"),
        (1, True, False, "revoked"),
        (1, False, True, "already used"),
    ],
)
def test_cannot_be_used_unless_pending(
    days: float, revoked: bool, used: bool, message: str
) -> None:
    """Each way of not being pending says so."""
    invite = new_invite()
    if used:
        invite = invite.mark_used(ctx_on_day(0), EntityId("5"))
    if revoked:
        invite = invite.mark_archived(ctx_on_day(0), JupiterArchivalReason.ADMIN)

    with pytest.raises(InputValidationError, match=message):
        invite.check_can_be_used(ctx_on_day(days).action_timestamp)


def test_cannot_be_used_twice() -> None:
    """Marking one used a second time fails."""
    invite = new_invite().mark_used(ctx_on_day(1), EntityId("5"))

    with pytest.raises(InputValidationError, match="already used"):
        invite.mark_used(ctx_on_day(2), EntityId("6"))
