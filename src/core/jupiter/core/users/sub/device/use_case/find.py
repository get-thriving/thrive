"""Use case for finding the devices of the user."""

from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.users.sub.device.root import Device
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class DeviceFindArgs(UseCaseArgsBase):
    """DeviceFind args."""


@use_case_result
class DeviceFindResult(UseCaseResultBase):
    """DeviceFind result."""

    devices: list[Device]


@readonly_use_case()
class DeviceFindUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[DeviceFindArgs, DeviceFindResult]
):
    """Use case for finding the devices of the user, the last seen first."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: DeviceFindArgs,
    ) -> DeviceFindResult:
        """Execute the command's action."""
        devices = await uow.get_for(Device).find_all(parent_ref_id=context.user.ref_id)
        return DeviceFindResult(
            devices=sorted(
                devices,
                key=lambda d: (d.last_seen_on, d.created_time),
                reverse=True,
            )
        )
