"""Which nudges a device gets."""

import abc

from jupiter.core.notifications.notification_kind import NotificationKind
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
    """Which nudges a device gets, and where they are sent to.

    A device has none until its user turns notifications on there.
    """

    device: ParentLink
    # Whose device it is, to find the users to nudge without loading every device.
    user_ref_id: EntityId
    kinds: list[NotificationKind]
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
        """Turn notifications on for a device, all kinds of them."""
        return DeviceNotificationSettings._create(
            ctx,
            device=ParentLink(device_ref_id),
            user_ref_id=user_ref_id,
            kinds=list(NotificationKind),
            push_address=push_address,
        )

    @update_record_action
    def turn_on(
        self, ctx: DomainContext, push_address: PushAddress
    ) -> "DeviceNotificationSettings":
        """Turn notifications on again, as they were or, with none chosen, all kinds."""
        return self._new_version(
            ctx,
            kinds=self.kinds or list(NotificationKind),
            push_address=push_address,
        )

    @update_record_action
    def choose(
        self, ctx: DomainContext, kinds: list[NotificationKind]
    ) -> "DeviceNotificationSettings":
        """Choose the kinds the device gets, none being fine too."""
        return self._new_version(ctx, kinds=[k for k in NotificationKind if k in kinds])

    @update_record_action
    def connect(
        self, ctx: DomainContext, push_address: PushAddress
    ) -> "DeviceNotificationSettings":
        """Note where to send to now, and leave the choices be."""
        return self._new_version(ctx, push_address=push_address)

    @update_record_action
    def disconnect(self, ctx: DomainContext) -> "DeviceNotificationSettings":
        """Forget where to send to, and keep the choices."""
        return self._new_version(ctx, push_address=None)

    def wants(self, kind: NotificationKind) -> bool:
        """Whether a kind of nudge can be sent to the device, and should."""
        return self.push_address is not None and kind in self.kinds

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
    """A repository of which nudges devices get."""

    @abc.abstractmethod
    async def find_all_for_user(
        self, user_ref_id: EntityId
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices of a user."""

    @abc.abstractmethod
    async def find_all_connected(self) -> list[DeviceNotificationSettings]:
        """Find those of every device, of any user, that can be sent something."""

    @abc.abstractmethod
    async def find_all_at(
        self, push_address: PushAddress
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices, of any user, with a push address."""
