"""Take a push address over from the devices that have it."""

from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.push_address import PushAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class TakeOverAddressService:
    """Take a push address over from the devices that have it.

    A browser is a device for each user who logs in from it, but it has one address. It
    belongs to whoever is there now, so nobody gets what is meant for somebody else.
    """

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        device_ref_id: EntityId,
        push_address: PushAddress,
    ) -> None:
        """Leave the address to one device alone."""
        repository = uow.get(DeviceNotificationSettingsRepository)
        for settings in await repository.find_all_at(push_address):
            if settings.key != device_ref_id:
                await repository.save(settings.disconnect(ctx))
