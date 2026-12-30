"""Use case for registering the device the user is on."""

from jupiter.core.app import (
    AppCore,
    AppDistribution,
    AppPlatform,
    AppShell,
    AppVersion,
)
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.service.remove import RemoveDeviceService
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class DeviceRegisterArgs(UseCaseArgsBase):
    """DeviceRegister args."""

    device_id: DeviceId
    # What the device went by before, if it may have: the id of the browser cookie,
    # for an app that now sends an id of its own.
    previous_device_id: DeviceId | None
    default_name: DeviceName
    app_shell: AppShell
    app_platform: AppPlatform
    app_distribution: AppDistribution
    app_version: AppVersion


@use_case_result
class DeviceRegisterResult(UseCaseResultBase):
    """DeviceRegister result."""

    device: Device


@mutation_use_case(exclude_component=[AppCore.CLI])
class DeviceRegisterUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        DeviceRegisterArgs, DeviceRegisterResult
    ]
):
    """Use case for registering the device the user is on, new or seen before."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: DeviceRegisterArgs,
    ) -> DeviceRegisterResult:
        """Execute the command's action."""
        ctx = context.domain_context
        today = context.user.local_date(ctx.action_timestamp)
        devices = {
            d.device_id: d
            for d in await uow.get_for(Device).find_all(
                parent_ref_id=context.user.ref_id
            )
        }
        device = devices.get(args.device_id)
        previous = (
            devices.get(args.previous_device_id)
            if args.previous_device_id is not None
            and args.previous_device_id != args.device_id
            else None
        )

        if device is None:
            device = previous
        elif previous is not None:
            # Both are the device the user is on, which should be there once.
            await RemoveDeviceService().do_it(ctx, uow, previous)

        if device is None:
            device = await uow.get_for(Device).create(
                Device.new_device(
                    ctx,
                    user_ref_id=context.user.ref_id,
                    device_id=args.device_id,
                    default_name=args.default_name,
                    app_shell=args.app_shell,
                    app_platform=args.app_platform,
                    app_distribution=args.app_distribution,
                    app_version=args.app_version,
                    today=today,
                )
            )
        else:
            device = await uow.get_for(Device).save(
                device.see_again(
                    ctx,
                    device_id=args.device_id,
                    default_name=args.default_name,
                    app_shell=args.app_shell,
                    app_platform=args.app_platform,
                    app_distribution=args.app_distribution,
                    app_version=args.app_version,
                    today=today,
                )
            )

        return DeviceRegisterResult(device=device)
