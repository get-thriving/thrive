"""Load one license of this instance, for an admin."""

from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseNotFoundError
from jupiter.core.licensing.license_summary import LicenseSummary
from jupiter.core.users.role import UserRole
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
class AdminLoadLicenseArgs(UseCaseArgsBase):
    """Admin load license args."""

    ref_id: EntityId


@use_case_result
class AdminLoadLicenseResult(UseCaseResultBase):
    """Admin load license result."""

    license: LicenseSummary


@readonly_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class AdminLoadLicenseUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        AdminLoadLicenseArgs, AdminLoadLicenseResult
    ]
):
    """Load one license of this instance, for an admin.

    Only the instance's licenses are its to show: the one each user starts with
    is theirs, and is found like a license that never was.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: AdminLoadLicenseArgs,
    ) -> AdminLoadLicenseResult:
        """Execute the command's action."""
        installed = await uow.get_for(License).load_by_id(args.ref_id)
        if installed.holder_kind != LicenseHolderKind.INSTANCE:
            raise LicenseNotFoundError(f"License with id {args.ref_id} not found")
        return AdminLoadLicenseResult(
            license=LicenseSummary.from_license(
                installed, self._time_provider.get_current_time()
            )
        )
