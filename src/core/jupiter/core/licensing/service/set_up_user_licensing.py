"""Set up what a new user has to do with licensing."""

from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class SetUpUserLicensingService:
    """Give a new user their license domain, and the license they start with.

    Every user gets a license of their own for 30 days, which is what counts on
    hosted. The first user of a deployment also gets the license of the
    instance, which is what counts on a self-hosted one: it is the only one
    that does, so people joining later don't extend it. Which of the two is
    used is the hosting's business, not this service's, so a deployment can be
    run as either.

    Meant to run in the same transaction that creates the user.
    """

    async def do_it(
        self, ctx: DomainContext, uow: DomainUnitOfWork, user_ref_id: EntityId
    ) -> LicenseDomain:
        """Create the license domain of the user, with their initial licenses."""
        license_domain = await uow.get_for(LicenseDomain).create(
            LicenseDomain.new_license_domain(ctx=ctx, user_ref_id=user_ref_id)
        )
        await self.issue_initial_licenses(ctx, uow, license_domain.ref_id)
        return license_domain

    async def issue_initial_licenses(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        license_domain_ref_id: EntityId,
    ) -> None:
        """Give a license domain the licenses a new user starts with."""
        await uow.get_for(License).create(
            License.new_initial_license(
                ctx=ctx,
                license_domain_ref_id=license_domain_ref_id,
                holder_kind=LicenseHolderKind.USER,
            )
        )
        await self._ensure_instance_license(ctx, uow, license_domain_ref_id)

    async def _ensure_instance_license(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        license_domain_ref_id: EntityId,
    ) -> None:
        """Give the instance its initial license, in a domain, if it has none."""
        has_instance_license = (
            len(
                await uow.get(LicenseRepository).find_all_for_holder(
                    LicenseHolderKind.INSTANCE, only_active=True
                )
            )
            > 0
        )
        if not has_instance_license:
            await uow.get_for(License).create(
                License.new_initial_license(
                    ctx=ctx,
                    license_domain_ref_id=license_domain_ref_id,
                    holder_kind=LicenseHolderKind.INSTANCE,
                )
            )
