"""Use case for no longer sending anything to the device the user is on."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.service.load_current_device import (
    LoadCurrentDeviceService,
)
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class NotificationsDisconnectArgs(UseCaseArgsBase):
    """NotificationsDisconnect args."""

    device_id: DeviceId


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsDisconnectUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationsDisconnectArgs, None]
):
    """Use case for no longer sending anything to the device the user is on.

    For when they log out. What they chose for the device is kept, for when they are back.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsDisconnectArgs,
    ) -> None:
        """Execute the command's action."""
        device = await LoadCurrentDeviceService().do_it(
            uow, context.user.ref_id, args.device_id
        )
        if device is None:
            return
        repository = uow.get(DeviceNotificationSettingsRepository)
        settings = await repository.load_by_key_optional(device.ref_id)
        if settings is not None:
            await repository.save(settings.disconnect(context.domain_context))
