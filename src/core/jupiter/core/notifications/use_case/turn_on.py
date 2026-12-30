"""Use case for turning notifications on for the device the user is on."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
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
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class NotificationsTurnOnArgs(UseCaseArgsBase):
    """NotificationsTurnOn args."""

    device_id: DeviceId
    push_address: PushAddress


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsTurnOnUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationsTurnOnArgs, None]
):
    """Use case for turning notifications on for the device the user is on.

    The device gets every kind the first time, and what was chosen for it after that.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsTurnOnArgs,
    ) -> None:
        """Execute the command's action."""
        ctx = context.domain_context
        device = await LoadCurrentDeviceService().do_it(
            uow, context.user.ref_id, args.device_id
        )
        if device is None:
            raise InputValidationError("Open Thrive on this device again, then retry")

        await TakeOverAddressService().do_it(ctx, uow, device.ref_id, args.push_address)
        repository = uow.get(DeviceNotificationSettingsRepository)
        settings = await repository.load_by_key_optional(device.ref_id)
        if settings is None:
            await repository.create(
                DeviceNotificationSettings.new_device_notification_settings(
                    ctx,
                    device_ref_id=device.ref_id,
                    user_ref_id=context.user.ref_id,
                    push_address=args.push_address,
                )
            )
        else:
            await repository.save(settings.turn_on(ctx, args.push_address))
