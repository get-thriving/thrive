"""Whether a device gets nudges, and where."""

import abc

from jupiter.core.notifications.push_address import PushAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import ParentLink
from jupiter.framework.record import (
    Record,
    create_record_action,
    record,
    update_record_action,
)
from jupiter.framework.storage.repository import RecordRepository


@record("Device")
class DeviceNotificationSettings(Record):
    """Whether a device gets nudges, and where they are sent to.

    A device has none until its user turns notifications on there. Which kinds there
    are to get is the same for all the devices of a user (`NotificationSettings`).
    """

    device: ParentLink
    # Whose device it is, to find the users to nudge without loading every device.
    user_ref_id: EntityId
    is_on: bool
    # None while nothing can be sent: the user logged out there, or the device is gone.
    push_address: PushAddress | None

    @staticmethod
    @create_record_action
    def new_device_notification_settings(
        ctx: DomainContext,
        device_ref_id: EntityId,
        user_ref_id: EntityId,
        push_address: PushAddress,
    ) -> "DeviceNotificationSettings":
        """Turn notifications on for a device."""
        return DeviceNotificationSettings._create(
            ctx,
            device=ParentLink(device_ref_id),
            user_ref_id=user_ref_id,
            is_on=True,
            push_address=push_address,
        )

    @update_record_action
    def turn_on(
        self, ctx: DomainContext, push_address: PushAddress
    ) -> "DeviceNotificationSettings":
        """Turn notifications on again, from the device itself."""
        return self._new_version(ctx, is_on=True, push_address=push_address)

    @update_record_action
    def switch(self, ctx: DomainContext, is_on: bool) -> "DeviceNotificationSettings":
        """Switch notifications on or off, and remember where to send them."""
        return self._new_version(ctx, is_on=is_on)

    @update_record_action
    def connect(
        self, ctx: DomainContext, push_address: PushAddress
    ) -> "DeviceNotificationSettings":
        """Note where to send to now, and leave them on or off."""
        return self._new_version(ctx, push_address=push_address)

    @update_record_action
    def disconnect(self, ctx: DomainContext) -> "DeviceNotificationSettings":
        """Forget where to send to, and leave them on or off."""
        return self._new_version(ctx, push_address=None)

    @property
    def raw_key(self) -> object:
        """The raw key of the settings."""
        return self.key

    @property
    def key(self) -> EntityId:
        """The key of the settings: the device."""
        return self.device.ref_id


class DeviceNotificationSettingsRepository(
    RecordRepository[DeviceNotificationSettings, EntityId], abc.ABC
):
    """A repository of which devices get nudges."""

    @abc.abstractmethod
    async def find_all_for_user(
        self, user_ref_id: EntityId
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices of a user."""

    @abc.abstractmethod
    async def find_all_to_send_to(self) -> list[DeviceNotificationSettings]:
        """Find those of every device, of any user, that is on and has an address."""

    @abc.abstractmethod
    async def find_all_at(
        self, push_address: PushAddress
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices, of any user, with a push address."""
