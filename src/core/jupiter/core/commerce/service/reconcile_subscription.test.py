"""Tests for issuing the licenses a subscription paid for."""

import pytest
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    SIGNING_KEY,
    CommerceWorld,
    context_at,
    days,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.verified_license import VerifiedLicense


def test_a_paid_invoice_issues_a_license_and_installs_it_for_a_hosted_user() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]

        issued = await w.reconcile(subscription)

        assert len(issued) == 1
        assert issued[0].channel == LicenseChannel.HOSTED
        assert issued[0].starts_at == days(0)
        assert issued[0].ends_at == days(30)
        assert issued[0].subscription_ref_id == subscription.ref_id
        assert issued[0].stripe_invoice_id == StripeInvoiceId("in_1")
        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].jti == issued[0].jti
        assert installed[0].source == LicenseSource.STRIPE
        assert installed[0].holder_kind == LicenseHolderKind.USER
        assert installed[0].channel == LicenseChannel.HOSTED
        assert installed[0].seats.the_seats == 1
        assert installed[0].grace_days.the_days == 15
        assert installed[0].starts_at == days(0)
        assert installed[0].ends_at == days(30)
        assert installed[0].status == LicenseStatus.ACTIVE
        assert installed[0].kid == SIGNING_KEY.kid
        assert installed[0].token == issued[0].token
        assert str(installed[0].licensee_email) == "ada@example.com"

    run_in_commerce_world(scenario)


def test_the_license_is_made_out_to_the_name_on_the_subscription() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(
            await w.customer(user), licensee="Ada's Studio"
        )
        w.stripe.invoices = [invoice(1, 0, 30)]

        await w.reconcile(subscription)

        assert str((await w.installed_for(user))[0].licensee_name) == "Ada's Studio"

    run_in_commerce_world(scenario)


def test_the_license_it_issued_is_signed_so_that_it_verifies() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]

        issued = (await w.reconcile(subscription))[0]

        verified = VerifiedLicense.from_license_text(
            issued.token, {SIGNING_KEY.kid: SIGNING_KEY.private_key.public_key()}
        )
        assert verified.claims.jti == issued.jti
        assert verified.claims.holder_user_ref_id == user.ref_id
        assert verified.claims.seats.the_seats == 1

    run_in_commerce_world(scenario)


def test_reconciling_again_issues_nothing_twice() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)

        issued_again = await w.reconcile(subscription)

        assert issued_again == []
        assert len(await w.all_issued()) == 1
        assert len(await w.installed_for(user)) == 1

    run_in_commerce_world(scenario)


def test_a_renewal_that_has_not_started_waits_and_takes_nothing_away() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, -20, 10)]
        await w.reconcile(subscription)

        # The renewal is paid some days before the current period runs out.
        w.stripe.invoices = [invoice(1, -20, 10), invoice(2, 10, 40)]
        await w.reconcile(subscription)

        installed = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert len(by_jti) == 2
        assert by_jti[str(installed["in_1"].jti)].status == LicenseStatus.ACTIVE
        assert by_jti[str(installed["in_2"].jti)].status == LicenseStatus.ACTIVE

    run_in_commerce_world(scenario)


def test_a_license_that_has_started_supersedes_the_ones_it_covers() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        # The first period ended a day ago, and is in its grace. The renewal has
        # started, and is the one that counts.
        w.stripe.invoices = [invoice(1, -20, -1), invoice(2, -1, 29)]

        await w.reconcile(subscription)

        issued = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert by_jti[str(issued["in_1"].jti)].status == LicenseStatus.SUPERSEDED
        assert by_jti[str(issued["in_2"].jti)].status == LicenseStatus.ACTIVE

    run_in_commerce_world(scenario)


def test_a_plan_change_issues_a_license_that_supersedes_the_current_one() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)
        monthly = await w.subscription(customer, PriceLookupKey.HOSTED_MONTHLY)
        w.stripe.invoices = [invoice(1, -10, 20)]
        await w.reconcile(monthly)

        # Monthly to yearly pays for a year, starting now.
        yearly = monthly.refresh(
            context_at(NOW),
            channel=LicenseChannel.HOSTED,
            price_lookup_key=PriceLookupKey.HOSTED_YEARLY,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=days(365),
            cancel_at_period_end=False,
            licensee_name=None,
        )
        yearly = await w.subscriptions.save(yearly)
        w.stripe.invoices = [invoice(1, -10, 20), invoice(2, 0, 365)]
        await w.reconcile(yearly)

        issued = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert by_jti[str(issued["in_1"].jti)].status == LicenseStatus.SUPERSEDED
        assert by_jti[str(issued["in_2"].jti)].status == LicenseStatus.ACTIVE
        assert by_jti[str(issued["in_2"].jti)].ends_at == days(365)

    run_in_commerce_world(scenario)


@pytest.mark.parametrize(
    "status",
    [SubscriptionStatus.PAST_DUE, SubscriptionStatus.CANCELED],
)
def test_a_subscription_that_is_not_paying_has_nothing_new(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user), status=status)
        w.stripe.invoices = [invoice(1, -20, 10)]
        await w.reconcile(subscription)

        # Nothing was paid since: the status alone issues nothing.
        issued = await w.reconcile(subscription, at=days(15))

        assert issued == []
        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].status == LicenseStatus.ACTIVE
        # The license is in grace, which is what runs out the old one.
        assert installed[0].grace_ends_at == days(25)

    run_in_commerce_world(scenario)


def test_an_invoice_whose_period_and_grace_are_over_issues_nothing() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        # Ended 40 days ago, and hosted grace is 15.
        w.stripe.invoices = [invoice(1, -70, -40)]

        issued = await w.reconcile(subscription)

        assert issued == []
        assert await w.installed_for(user) == []

    run_in_commerce_world(scenario)


def test_a_self_hosted_subscription_is_issued_a_license_and_nothing_is_installed() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(
            customer, PriceLookupKey.SELFHOSTED_YEARLY, licensee="The Smiths"
        )
        w.stripe.invoices = [invoice(1, 0, 365)]

        issued = await w.reconcile(subscription)

        assert len(issued) == 1
        assert issued[0].channel == LicenseChannel.SELF_HOSTED
        assert issued[0].seats.the_seats == 5
        verified = VerifiedLicense.from_license_text(
            issued[0].token, {SIGNING_KEY.kid: SIGNING_KEY.private_key.public_key()}
        )
        assert verified.claims.holder_kind == LicenseHolderKind.INSTANCE
        assert verified.claims.holder_user_ref_id is None
        assert verified.claims.grace_days.the_days == 30
        assert str(verified.claims.licensee_name) == "The Smiths"
        # Hosted installs it for the user: a self-hosted license is a file.
        assert await w.licenses.find_all_for_holder(LicenseHolderKind.INSTANCE) == []

    run_in_commerce_world(scenario)


def test_a_hosted_subscription_of_a_customer_who_is_no_user_is_issued_nothing() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await w.subscription(await w.customer(None))
        w.stripe.invoices = [invoice(1, 0, 30)]

        assert await w.reconcile(subscription) == []
        assert await w.all_issued() == []

    run_in_commerce_world(scenario)


def test_nothing_is_issued_without_a_signing_key() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await w.subscription(await w.customer(await w.user()))
        w.stripe.invoices = [invoice(1, 0, 30)]

        with pytest.raises(RuntimeError, match="LICENSE_SIGNING"):
            await w.reconciler(None).do_it(context_at(NOW), subscription)

    run_in_commerce_world(scenario)
