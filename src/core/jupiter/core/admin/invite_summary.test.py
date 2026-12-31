"""Tests for what an admin sees of an invite."""

from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.invite_summary import AdminInviteSummary
from jupiter.core.admin.testing.fakes import new_invite, on_day


def test_a_summary_is_made_from_an_invite() -> None:
    """With the invite's fields, and its status at the time asked."""
    invite = new_invite(note="For the team")

    summary = AdminInviteSummary.from_invite(invite, on_day(1))

    assert summary.ref_id == invite.ref_id
    assert summary.external_id == invite.external_id
    assert summary.email_address == invite.email_address
    assert summary.note == invite.note
    assert summary.status == InviteStatus.PENDING
    assert summary.created_time == invite.created_time
    assert summary.expires_time == invite.expires_time


def test_the_status_depends_on_when_it_is_asked() -> None:
    """The same invite has expired a month later."""
    invite = new_invite()

    assert AdminInviteSummary.from_invite(invite, on_day(30)).status == (
        InviteStatus.EXPIRED
    )
