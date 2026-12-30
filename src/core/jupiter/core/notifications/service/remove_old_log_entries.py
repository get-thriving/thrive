"""Remove what was decided about the nudges of a while ago."""

from typing import Final

from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntryRepository,
)
from jupiter.core.users.root import User
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork

# Only today's entries do anything. The rest are there to look into what happened.
DAYS_TO_KEEP: Final[int] = 90


class RemoveOldNotificationLogEntriesService:
    """Remove what was decided about the nudges of a while ago (ADR 0032)."""

    async def do_it(self, ctx: DomainContext, uow: DomainUnitOfWork, user: User) -> int:
        """Remove them, and give how many there were."""
        oldest_to_keep = user.local_date(ctx.action_timestamp).subtract_days(
            DAYS_TO_KEEP
        )
        return await uow.get(NotificationLogEntryRepository).remove_all_before(
            user.ref_id, oldest_to_keep
        )
