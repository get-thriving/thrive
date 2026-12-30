"""Remove a device of a user."""

from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.users.sub.device.root import Device
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class RemoveDeviceService:
    """Remove a device of a user, and which nudges it got with it."""

    async def do_it(
        self, ctx: DomainContext, uow: DomainUnitOfWork, device: Device
    ) -> None:
        """Remove it."""
        settings_repository = uow.get(DeviceNotificationSettingsRepository)
        if await settings_repository.load_by_key_optional(device.ref_id) is not None:
            await settings_repository.remove(device.ref_id)
        await uow.get_for(Device).remove(ctx, device.ref_id)
