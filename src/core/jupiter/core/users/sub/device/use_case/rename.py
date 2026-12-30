"""Use case for renaming a device of the user."""

from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.service.load_for_user import (
    LoadDeviceForUserService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class DeviceRenameArgs(UseCaseArgsBase):
    """DeviceRename args."""

    ref_id: EntityId
    name: DeviceName


@mutation_use_case()
class DeviceRenameUseCase(
    JupiterTransactionalLoggedInMutationUseCase[DeviceRenameArgs, None]
):
    """Use case for renaming a device of the user."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: DeviceRenameArgs,
    ) -> None:
        """Execute the command's action."""
        device = await LoadDeviceForUserService().do_it(
            uow, context.user.ref_id, args.ref_id
        )
        await uow.get_for(Device).save(
            device.rename(context.domain_context, name=args.name)
        )
