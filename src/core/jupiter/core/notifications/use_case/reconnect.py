"""Use case for noting where the device the user is on gets its pushes now."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.service.load_current_device import (
    LoadCurrentDeviceService,
)
from jupiter.core.notifications.service.take_over_address import (
    TakeOverAddressService,
)
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class NotificationsReconnectArgs(UseCaseArgsBase):
    """NotificationsReconnect args."""

    device_id: DeviceId
    push_address: PushAddress


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsReconnectUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationsReconnectArgs, None]
):
    """Use case for noting where the device the user is on gets its pushes now.

    The page asks for this by itself, after the user logs in again or when the push
    service moved the device. So it turns nothing on: for a device the user never turned
    notifications on for, it does nothing.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsReconnectArgs,
    ) -> None:
        """Execute the command's action."""
        ctx = context.domain_context
        device = await LoadCurrentDeviceService().do_it(
            uow, context.user.ref_id, args.device_id
        )
        if device is None:
            return
        repository = uow.get(DeviceNotificationSettingsRepository)
        settings = await repository.load_by_key_optional(device.ref_id)
        if settings is None:
            return
        await TakeOverAddressService().do_it(ctx, uow, device.ref_id, args.push_address)
        await repository.save(settings.connect(ctx, args.push_address))
