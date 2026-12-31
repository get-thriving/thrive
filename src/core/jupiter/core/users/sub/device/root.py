"""A device a user uses Thrive on."""

from typing import Final

from jupiter.core.app import AppDistribution, AppPlatform, AppShell, AppVersion
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
)
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    IsRefId,
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.record import ContainsOneRecord

# What runs the web UI. The rest (the CLI, the API, the MCP) are not devices.
_DEVICE_SHELLS: Final[frozenset[AppShell]] = frozenset(
    {
        AppShell.BROWSER,
        AppShell.PWA,
        AppShell.DESKTOP_ELECTRON,
        AppShell.MOBILE_CAPACITOR,
    }
)


@entity("User")
class Device(LeafSupportEntity):
    """A device a user uses Thrive on: one browser, or one install of an app.

    The same browser is a device for each user who logs in from it (ADR 0031).
    """

    user: ParentLink
    name: DeviceName
    # Whether the user picked the name. If not, it follows what the device is.
    has_chosen_name: bool
    device_id: DeviceId
    app_shell: AppShell
    app_platform: AppPlatform
    app_distribution: AppDistribution
    app_version: AppVersion
    # A day of the user, and not a moment, since a device registers once a day.
    last_seen_on: ADate

    notification_settings = ContainsOneRecord(
        DeviceNotificationSettings, device_ref_id=IsRefId()
    )

    @staticmethod
    @create_entity_action
    def new_device(
        ctx: DomainContext,
        user_ref_id: EntityId,
        device_id: DeviceId,
        default_name: DeviceName,
        app_shell: AppShell,
        app_platform: AppPlatform,
        app_distribution: AppDistribution,
        app_version: AppVersion,
        today: ADate,
    ) -> "Device":
        """Add a device to the ones of the user."""
        Device._check_shell(app_shell)
        return Device._create(
            ctx,
            user=ParentLink(user_ref_id),
            name=default_name,
            has_chosen_name=False,
            device_id=device_id,
            app_shell=app_shell,
            app_platform=app_platform,
            app_distribution=app_distribution,
            app_version=app_version,
            last_seen_on=today,
        )

    @update_entity_action
    def see_again(
        self,
        ctx: DomainContext,
        device_id: DeviceId,
        default_name: DeviceName,
        app_shell: AppShell,
        app_platform: AppPlatform,
        app_distribution: AppDistribution,
        app_version: AppVersion,
        today: ADate,
    ) -> "Device":
        """Note that the device was used again, and what it is now.

        The id is new when an app starts sending one of its own.
        """
        Device._check_shell(app_shell)
        return self._new_version(
            ctx,
            name=self.name if self.has_chosen_name else default_name,
            device_id=device_id,
            app_shell=app_shell,
            app_platform=app_platform,
            app_distribution=app_distribution,
            app_version=app_version,
            last_seen_on=today,
        )

    @update_entity_action
    def rename(self, ctx: DomainContext, name: DeviceName) -> "Device":
        """Give the device a name of the user's choosing, which it then keeps."""
        return self._new_version(ctx, name=name, has_chosen_name=True)

    @staticmethod
    def _check_shell(app_shell: AppShell) -> None:
        if app_shell not in _DEVICE_SHELLS:
            raise InputValidationError(
                f"What runs in {app_shell.value} is not a device"
            )
