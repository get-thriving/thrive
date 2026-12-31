"""Put a verified license in force."""

from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class InstallLicenseService:
    """Install a verified license under a license domain, superseding what it covers.

    A new license supersedes the active ones it covers: those that end no later
    than it does, and only once it has started. So a renewal that starts later
    waits, and an older file that runs longer never takes anything away. The
    ones it looks at are those of the same holder: all of the instance's, or the
    user's own, whichever the license is for.

    It is what uploading a file on an instance does, and what commerce does for
    a license it issued to a hosted user, so the rule is one.

    Meant to run in the transaction that records why the license is being installed.
    """

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        license_domain_ref_id: EntityId,
        verified: VerifiedLicense,
        source: LicenseSource,
    ) -> License:
        """Install the license, and supersede the ones it covers."""
        claims = verified.claims
        licenses = uow.get(LicenseRepository)
        if claims.starts_at <= ctx.action_timestamp:
            for existing in await licenses.find_all_for_holder(
                claims.holder_kind,
                (
                    license_domain_ref_id
                    if claims.holder_kind == LicenseHolderKind.USER
                    else None
                ),
                only_active=True,
            ):
                if existing.ends_at <= claims.ends_at:
                    await licenses.save(existing.supersede(ctx))

        return await licenses.create(
            License.new_license(
                ctx=ctx,
                license_domain_ref_id=license_domain_ref_id,
                holder_kind=claims.holder_kind,
                channel=claims.channel,
                source=source,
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
