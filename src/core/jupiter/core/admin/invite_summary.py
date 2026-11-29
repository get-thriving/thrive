"""What an admin sees about an invite."""

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class AdminInviteSummary(CompositeValue):
    """What an admin sees about an invite, with where it is in its life."""

    ref_id: EntityId
    external_id: InviteExternalId
    email_address: EmailAddress
    note: InviteNote | None
    status: InviteStatus
    created_time: Timestamp
    expires_time: Timestamp

    @staticmethod
    def from_invite(invite: Invite, right_now: Timestamp) -> "AdminInviteSummary":
        """Build the summary of an invite as of the given time."""
        return AdminInviteSummary(
            ref_id=invite.ref_id,
            external_id=invite.external_id,
            email_address=invite.email_address,
            note=invite.note,
            status=invite.status_at(right_now),
            created_time=invite.created_time,
            expires_time=invite.expires_time,
        )
