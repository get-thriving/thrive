"""Use case for loading a device of the user."""

from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.service.load_for_user import (
    LoadDeviceForUserService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class DeviceLoadArgs(UseCaseArgsBase):
    """DeviceLoad args."""

    ref_id: EntityId


@use_case_result
class DeviceLoadResult(UseCaseResultBase):
    """DeviceLoad result."""

    device: Device


@readonly_use_case()
class DeviceLoadUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[DeviceLoadArgs, DeviceLoadResult]
):
    """Use case for loading a device of the user."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: DeviceLoadArgs,
    ) -> DeviceLoadResult:
        """Execute the command's action."""
        device = await LoadDeviceForUserService().do_it(
            uow, context.user.ref_id, args.ref_id
        )
        return DeviceLoadResult(device=device)
