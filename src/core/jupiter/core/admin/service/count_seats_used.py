"""Count the seats an instance is using."""

from jupiter.core.admin.invite import Invite
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.users.root import User
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class CountSeatsUsedService:
    """Counts the seats of an instance that are taken.

    A seat is taken by a user who is not archived, and by an invite that is still
    pending, so that an admin can't hand out more invites than there are seats.
    The licensing slice never imports this: it is the admin's to count, since the
    invites are.
    """

    async def do_it(self, uow: DomainUnitOfWork, right_now: Timestamp) -> int:
        """The seats taken, at the time."""
        users = await uow.get_for(User).find_all()
        invites = await uow.get_for(Invite).find_all_generic()
        pending = [
            invite
            for invite in invites
            if invite.status_at(right_now) == InviteStatus.PENDING
        ]
        return len(users) + len(pending)
