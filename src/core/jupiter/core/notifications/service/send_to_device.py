"""Send a nudge to a device."""

from typing import Final

from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine


class SendToDeviceService:
    """Send a nudge to a device, and forget its address once nothing answers there."""

    _storage_engine: Final[DomainStorageEngine]
    _sender: Final[NotificationSender]

    def __init__(
        self, storage_engine: DomainStorageEngine, sender: NotificationSender
    ) -> None:
        """Constructor."""
        self._storage_engine = storage_engine
        self._sender = sender

    async def do_it(
        self,
        ctx: DomainContext,
        device_ref_id: EntityId,
        push_address: PushAddress,
        notification: Notification,
    ) -> PushAnswer:
        """Send it, outside of any transaction, and say what came of it."""
        answer = await self._sender.send(push_address, notification)
        if answer == PushAnswer.DEVICE_GONE:
            async with self._storage_engine.get_unit_of_work() as uow:
                repository = uow.get(DeviceNotificationSettingsRepository)
                settings = await repository.load_by_key_optional(device_ref_id)
                # The device may have given us a new one in the meantime.
                if settings is not None and settings.push_address == push_address:
                    await repository.save(settings.disconnect(ctx))
        return answer
