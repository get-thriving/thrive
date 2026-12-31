"""Tests for taking back what an invoice bought, after a refund."""

from jupiter.core.commerce.service.revoke_issued_licenses import (
    RevokeIssuedLicensesService,
)
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.testing.builders import (
    a_customer,
    a_subscription,
    an_issued_license,
)
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.builders import DEV_LICENSE_KID
from jupiter.core.testing.world import World


async def _revoke(world: World, invoice: str = "in_1") -> int:
    return await RevokeIssuedLicensesService(world.ports.domain_storage_engine).do_it(
        world.domain_context(), StripeInvoiceId(invoice)
    )


async def _install(world: World, issued: IssuedLicense) -> License:
    """Install what was issued, as commerce does for a hosted user."""
    async with world.uow() as uow:
        domain = await uow.get_for(LicenseDomain).load_by_parent(world.user_ref_id)
        return await uow.get_for(License).create(
            License.new_license(
                world.domain_context(),
                license_domain_ref_id=domain.ref_id,
                holder_kind=LicenseHolderKind.USER,
                channel=issued.channel,
                source=LicenseSource.STRIPE,
                seats=issued.seats,
                starts_at=issued.starts_at,
                ends_at=issued.ends_at,
                grace_days=LicenseGraceDays(15),
                token=issued.token,
                jti=issued.jti,
                kid=DEV_LICENSE_KID,
                licensee_name=None,
                licensee_email=None,
            )
        )


async def _reload(
    world: World, issued: IssuedLicense, installed: License | None
) -> tuple[IssuedLicense, License | None]:
    async with world.uow() as uow:
        again = await uow.get_for(IssuedLicense).load_by_id(issued.ref_id)
        lic = (
            await uow.get(LicenseRepository).load_by_id(installed.ref_id)
            if installed is not None
            else None
        )
    return again, lic


async def test_a_hosted_refund_revokes_the_issued_and_the_installed(
    world: World,
) -> None:
    """Both go, and it says one license was issued for the invoice."""
    subscription = await a_subscription(
        world, await a_customer(world, user_ref_id=world.user_ref_id)
    )
    issued = await an_issued_license(world, subscription, "in_1")
    installed = await _install(world, issued)
    other = await an_issued_license(world, subscription, "in_2")

    assert await _revoke(world) == 1

    issued_after, installed_after = await _reload(world, issued, installed)
    other_after, _ = await _reload(world, other, None)
    assert issued_after.revoked_at == world.time.get_current_time()
    assert installed_after is not None
    assert installed_after.status == LicenseStatus.REVOKED
    assert not other_after.is_revoked


async def test_revoking_twice_changes_nothing(world: World) -> None:
    """A refund delivered twice keeps the first revocation."""
    subscription = await a_subscription(
        world, await a_customer(world, user_ref_id=world.user_ref_id)
    )
    issued = await an_issued_license(world, subscription)
    installed = await _install(world, issued)
    await _revoke(world)
    first, _ = await _reload(world, issued, installed)
    world.time.advance(days=1)

    assert await _revoke(world) == 1

    second, lic = await _reload(world, issued, installed)
    assert second.revoked_at == first.revoked_at
    assert second.version == first.version
    assert lic is not None
    assert lic.status == LicenseStatus.REVOKED


async def test_a_self_hosted_refund_revokes_only_the_record(world: World) -> None:
    """The file is somewhere else; installed licenses with the jti are not touched."""
    subscription = await a_subscription(
        world,
        await a_customer(world),
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
    )
    issued = await an_issued_license(world, subscription)
    installed = await _install(world, issued)

    assert await _revoke(world) == 1

    issued_after, installed_after = await _reload(world, issued, installed)
    assert issued_after.is_revoked
    assert installed_after is not None
    assert installed_after.status == LicenseStatus.ACTIVE


async def test_an_invoice_nothing_was_issued_for_revokes_nothing(
    world: World,
) -> None:
    """Zero issued, zero revoked."""
    assert await _revoke(world, "in_unknown") == 0


async def test_a_hosted_license_never_installed_is_still_revoked(
    world: World,
) -> None:
    """No installed license to find is no error."""
    subscription = await a_subscription(
        world, await a_customer(world, user_ref_id=world.user_ref_id)
    )
    issued = await an_issued_license(world, subscription)

    assert await _revoke(world) == 1

    issued_after, _ = await _reload(world, issued, None)
    assert issued_after.is_revoked
