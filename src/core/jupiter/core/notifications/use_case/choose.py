"""Use case for choosing which nudges a device gets."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification_kind import NotificationKind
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
class NotificationsChooseArgs(UseCaseArgsBase):
    """NotificationsChoose args."""

    device_ref_id: EntityId
    # All that the device gets from now on. None at all is fine.
    kinds: list[NotificationKind]


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationsChooseUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationsChooseArgs, None]
):
    """Use case for choosing which nudges a device gets, which can be any of the user's.

    Only the device itself can turn notifications on, as it has to say where to send them.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationsChooseArgs,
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
        await repository.save(settings.choose(context.domain_context, args.kinds))
