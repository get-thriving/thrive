"""Make a license file by hand, in the CLI, for testing."""

from jupiter.core.app import AppCore
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterLoggedInReadonlyUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.duration_days import LicenseDurationDays
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.users.role import UserRole
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class IssueManualLicenseArgs(UseCaseArgsBase):
    """Issue manual license args."""

    seats: LicenseSeats
    duration_days: LicenseDurationDays
    grace_days: LicenseGraceDays
    licensee_name: LicenseeName | None
    licensee_email: EmailAddress | None


@use_case_result
class IssueManualLicenseResult(UseCaseResultBase):
    """Issue manual license result."""

    # The content of a `.thrive-license` file, to upload as it is.
    token: LicenseTokenText


@readonly_use_case(
    UserRole.ADMIN,
    only_for_component=[AppCore.CLI],
    exclude_globally=[Hosting.HOSTED_GLOBAL],
)
class IssueManualLicenseUseCase(
    JupiterLoggedInReadonlyUseCase[IssueManualLicenseArgs, IssueManualLicenseResult]
):
    """Make a license file by hand, in the CLI, for testing.

    It signs a self-hosted license with the key this deployment is configured to
    sign with, which on a developer's machine is the one `mise run install` made.
    It stores nothing: the file is for somebody to upload, as a buyer would. A
    deployment with no signing key has nothing to sign with, and says so.
    """

    async def _execute(
        self,
        context: JupiterLoggedInReadonlyContext,
        args: IssueManualLicenseArgs,
    ) -> IssueManualLicenseResult:
        """Execute the command's action."""
        signing_key = self._global_properties.license_signing_key
        if signing_key is None:
            raise InputValidationError(
                "This deployment has no key to sign licenses with. Set "
                "LICENSE_SIGNING_KID and LICENSE_SIGNING_PRIVATE_KEY, or run "
                "`mise run install` for the development one."
            )
        starts_at = self._time_provider.get_current_time()
        claims = LicenseClaims(
            jti=LicenseJti.new_jti(),
            channel=LicenseChannel.SELF_HOSTED,
            holder_kind=LicenseHolderKind.INSTANCE,
            holder_user_ref_id=None,
            seats=args.seats,
            starts_at=starts_at,
            ends_at=starts_at.add_minutes(args.duration_days.the_days * 24 * 60),
            grace_days=args.grace_days,
            licensee_name=args.licensee_name,
            licensee_email=args.licensee_email,
        )
        return IssueManualLicenseResult(
            token=LicenseTokenText.from_claims(claims, signing_key)
        )
