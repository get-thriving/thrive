"""Use case for loading the notifications of the user."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.device_notifications import DeviceNotifications
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.notifications.push_channel import PushChannel
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class NotificationsLoadArgs(UseCaseArgsBase):
    """NotificationsLoad args."""


@use_case_result
class NotificationsLoadResult(UseCaseResultBase):
    """NotificationsLoad result."""

    notification_settings: NotificationSettings
    # Only of the devices the user ever turned notifications on for.
    devices: list[DeviceNotifications]
    # The channels that notifications can be turned on with here.
    channels: list[PushChannel]
    # What a browser subscribes with. None if there is no web push.
    web_push_public_key: str | None


@readonly_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsLoadUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        NotificationsLoadArgs, NotificationsLoadResult
    ]
):
    """Use case for loading which nudges the user gets, when, and on which devices."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: NotificationsLoadArgs,
    ) -> NotificationsLoadResult:
        """Execute the command's action."""
        settings = await uow.get_for(NotificationSettings).load_by_parent(
            context.user.ref_id
        )
        devices = await uow.get(DeviceNotificationSettingsRepository).find_all_for_user(
            context.user.ref_id
        )
        return NotificationsLoadResult(
            notification_settings=settings,
            devices=[
                DeviceNotifications(
                    device_ref_id=device.key,
                    is_on=device.is_on,
                    is_connected=device.push_address is not None,
                )
                for device in devices
            ],
            channels=self._ports.notification_sender.channels,
            web_push_public_key=self._ports.notification_sender.web_push_public_key,
        )
