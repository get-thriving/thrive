"""Use case for switching the notifications of a device on or off."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.users.sub.device.service.load_for_user import (
    LoadDeviceForUserService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class NotificationsSwitchDeviceArgs(UseCaseArgsBase):
    """NotificationsSwitchDevice args."""

    device_ref_id: EntityId
    is_on: bool


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsSwitchDeviceUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationsSwitchDeviceArgs, None]
):
    """Use case for switching the notifications of any device of the user on or off.

    The first time they have to be turned on from the device itself, as it has to say
    where to send them.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsSwitchDeviceArgs,
    ) -> None:
        """Execute the command's action."""
        device = await LoadDeviceForUserService().do_it(
            uow, context.user.ref_id, args.device_ref_id
        )
        repository = uow.get(DeviceNotificationSettingsRepository)
        settings = await repository.load_by_key_optional(device.ref_id)
        if settings is None:
            raise InputValidationError(
                "Notifications have to be turned on from the device itself"
            )
        await repository.save(settings.switch(context.domain_context, args.is_on))
