"""Install a license file on this instance, for an admin."""

from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.license_summary import LicenseSummary
from jupiter.core.licensing.public_keys import trusted_public_keys
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.users.role import UserRole
from jupiter.framework.errors import InputValidationError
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
class UploadLicenseArgs(UseCaseArgsBase):
    """Upload license args."""

    token: LicenseTokenText


@use_case_result
class UploadLicenseResult(UseCaseResultBase):
    """Upload license result."""

    new_license: LicenseSummary
    # Where the instance stands once the license is in.
    access: Access


@mutation_use_case(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
class UploadLicenseUseCase(
    JupiterTransactionalLoggedInMutationUseCase[UploadLicenseArgs, UploadLicenseResult]
):
    """Install a license file on this instance, for an admin.

    The file is checked against the keys this install trusts. A license that is
    for hosted, that was uploaded before, or that has already run out is refused,
    and the message says which. It sits under the license domain of the admin who
    uploads it, and applies to the whole instance.

    It replaces the licenses it covers: those that end no later than it does,
    when it has already started. A renewal that starts later waits, and an older
    file with a longer run left never takes anything away.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: UploadLicenseArgs,
    ) -> UploadLicenseResult:
        """Execute the command's action."""
        ctx = context.domain_context
        right_now = ctx.action_timestamp

        verified = VerifiedLicense.from_license_text(
            args.token,
            trusted_public_keys(
                self._global_properties.env, self._global_properties.license_signing_key
            ),
        )
        claims = verified.claims
        if claims.channel != LicenseChannel.SELF_HOSTED:
            raise InputValidationError(
                "This license is for hosted Thrive. An instance needs a self-hosted "
                "license."
            )

        licenses = uow.get(LicenseRepository)
        if await licenses.find_by_jti(claims.jti) is not None:
            raise InputValidationError("This license was already uploaded.")
        grace_ends_at = claims.ends_at.add_minutes(claims.grace_days.the_days * 24 * 60)
        if right_now >= grace_ends_at:
            raise InputValidationError(
                "This license ran out on "
                f"{grace_ends_at.the_ts.to_date_string()} and can't be used."
            )

        license_domain = await uow.get_for(LicenseDomain).load_by_parent(
            context.user.ref_id
        )
        if claims.starts_at <= right_now:
            for existing in await licenses.find_all_for_holder(
                LicenseHolderKind.INSTANCE, only_active=True
            ):
                if existing.ends_at <= claims.ends_at:
                    await licenses.save(existing.supersede(ctx))

        installed = await licenses.create(
            License.new_license(
                ctx=ctx,
                license_domain_ref_id=license_domain.ref_id,
                holder_kind=claims.holder_kind,
                channel=claims.channel,
                source=LicenseSource.UPLOAD,
                seats=claims.seats,
                starts_at=claims.starts_at,
                ends_at=claims.ends_at,
                grace_days=claims.grace_days,
                token=verified.token,
                jti=claims.jti,
                kid=verified.kid,
                licensee_name=claims.licensee_name,
                licensee_email=claims.licensee_email,
            )
        )
        access = await ResolveAccessService(self._global_properties.hosting).do_it(
            uow, context.user, right_now
        )
        return UploadLicenseResult(
            new_license=LicenseSummary.from_license(installed, right_now),
            access=access,
        )
