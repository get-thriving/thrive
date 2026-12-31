"""Tests for the admin's list of invites."""

import asyncio

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.admin.testing.fakes import (
    DaysTimeProvider,
    FakeInvitesUow,
    ctx_on_day,
    new_invite,
)
from jupiter.core.admin.use_case.find_invites import (
    AdminFindInvitesArgs,
    AdminFindInvitesUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId


# Listing invites.
def test_find_gives_all_of_them_newest_first_with_status() -> None:
    """Revoked and used ones are there too."""
    admin = local_user("1", UserRole.ADMIN)
    old = new_invite("10", "old@example.com")
    newer = Invite.new_invite(
        ctx_on_day(2),
        admin_domain_ref_id=EntityId(f"d{admin.ref_id}"),
        email_address=EmailAddress("new@example.com"),
        note=None,
    ).assign_ref_id(EntityId("11"))
    revoked = new_invite("12", "gone@example.com").mark_archived(
        ctx_on_day(1), JupiterArchivalReason.ADMIN
    )
    uow = FakeInvitesUow([admin], [old, newer, revoked])
    use_case = bare_use_case(
        AdminFindInvitesUseCase, _time_provider=DaysTimeProvider(3)
    )

    result = asyncio.run(
        use_case._perform_transactional_read(
            uow, make_readonly_context(admin), AdminFindInvitesArgs()
        )
    )

    assert str(result.invites[0].email_address) == "new@example.com"
    assert {str(i.email_address): i.status for i in result.invites} == {
        "old@example.com": InviteStatus.PENDING,
        "new@example.com": InviteStatus.PENDING,
        "gone@example.com": InviteStatus.REVOKED,
    }
