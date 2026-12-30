"""Use case for sending a test notification to a device."""

from typing import Final

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.common.url_path import UrlPath
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.service.send_to_device import SendToDeviceService
from jupiter.core.users.sub.device.service.load_for_user import (
    LoadDeviceForUserService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

_EXPIRES_AFTER_MINS: Final[int] = 10


@use_case_args
class NotificationsSendTestArgs(UseCaseArgsBase):
    """NotificationsSendTest args."""

    device_ref_id: EntityId


@use_case_result
class NotificationsSendTestResult(UseCaseResultBase):
    """NotificationsSendTest result."""

    answer: PushAnswer


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsSendTestUseCase(
    JupiterLoggedInMutationUseCase[
        NotificationsSendTestArgs, NotificationsSendTestResult
    ]
):
    """Use case for sending a test notification to a device, to see that it gets there."""

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsSendTestArgs,
    ) -> NotificationsSendTestResult:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            device = await LoadDeviceForUserService().do_it(
                uow, context.user.ref_id, args.device_ref_id
            )
            settings = await uow.get(
                DeviceNotificationSettingsRepository
            ).load_by_key_optional(device.ref_id)
        if settings is None or not settings.is_on or settings.push_address is None:
            raise InputValidationError("Notifications are off on this device")

        ctx = context.domain_context
        answer = await SendToDeviceService(
            self._ports.domain_storage_engine, self._ports.notification_sender
        ).do_it(
            ctx,
            device.ref_id,
            settings.push_address,
            Notification(
                title="It works",
                text="This is how Thrive will nudge you on this device.",
                path=UrlPath(f"/app/workspace/account/devices/{device.ref_id}"),
                expires_at=ctx.action_timestamp.add_minutes(_EXPIRES_AFTER_MINS),
            ),
        )
        return NotificationsSendTestResult(answer=answer)
