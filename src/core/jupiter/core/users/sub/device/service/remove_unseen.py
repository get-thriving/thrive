"""Remove the devices a user has stopped using."""

from typing import Final

from jupiter.core.users.root import User
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.service.remove import RemoveDeviceService
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork

# A login lasts 30 days, so a device not seen for this long has been logged out for
# a while.
UNSEEN_DAYS_TO_KEEP: Final[int] = 90


class RemoveUnseenDevicesService:
    """Remove the devices a user has not been seen on for a while (ADR 0031)."""

    async def do_it(self, ctx: DomainContext, uow: DomainUnitOfWork, user: User) -> int:
        """Remove them, and give how many there were."""
        oldest_to_keep = user.local_date(ctx.action_timestamp).subtract_days(
            UNSEEN_DAYS_TO_KEEP
        )
        unseen = [
            d
            for d in await uow.get_for(Device).find_all(
                parent_ref_id=user.ref_id, allow_archived=True
            )
            if d.last_seen_on < oldest_to_keep
        ]
        for device in unseen:
            await RemoveDeviceService().do_it(ctx, uow, device)
        return len(unseen)
