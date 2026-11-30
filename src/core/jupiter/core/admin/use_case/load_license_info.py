"""Load the license of this instance and where it stands, for an admin."""

from jupiter.core.admin.service.count_seats_used import CountSeatsUsedService
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import LicenseRepository
from jupiter.core.licensing.license_summary import LicenseSummary
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.users.role import UserRole
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AdminLoadLicenseInfoArgs(UseCaseArgsBase):
    """Admin load license info args."""


@use_case_result
class AdminLoadLicenseInfoResult(UseCaseResultBase):
    """Admin load license info result."""

    access: Access
    # The license that `access` comes from, if there is one.
    current: LicenseSummary | None
    # All of them, the superseded and revoked ones too, newest first.
    licenses: list[LicenseSummary]
    seats_used: int


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminLoadLicenseInfoUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        AdminLoadLicenseInfoArgs, AdminLoadLicenseInfoResult
    ]
):
    """Load the license of this instance and where it stands, for an admin.

    It sits with the admin use cases, and not with the licensing ones, because it
    shows the seats used, which count invites.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminLoadLicenseInfoArgs,
    ) -> AdminLoadLicenseInfoResult:
        """Execute the command's action."""
        right_now = self._time_provider.get_current_time()
        access = await ResolveAccessService(self._global_properties.hosting).do_it(
            uow, context.user, right_now
        )
        licenses = [
            LicenseSummary.from_license(installed, right_now)
            for installed in await uow.get(LicenseRepository).find_all_for_holder(
                LicenseHolderKind.INSTANCE
            )
        ]
        return AdminLoadLicenseInfoResult(
            access=access,
            current=next(
                (
                    summary
                    for summary in licenses
                    if summary.ref_id == access.license_ref_id
                ),
                None,
            ),
            licenses=licenses,
            seats_used=await CountSeatsUsedService().do_it(uow, right_now),
        )
