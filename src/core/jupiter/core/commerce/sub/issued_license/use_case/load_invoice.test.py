"""Tests for a user loading one of their invoices."""

import pytest
from jupiter.core.commerce.sub.issued_license.root import IssuedLicenseNotFoundError
from jupiter.core.commerce.sub.issued_license.use_case.load_invoice import (
    InvoiceLoadArgs,
    InvoiceLoadUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import read_as


def test_an_invoice_and_its_subscription_load_for_their_owner() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]

        invoice_loaded = await read_as(
            w,
            InvoiceLoadUseCase,
            user,
            InvoiceLoadArgs(ref_id=issued.ref_id),
        )

        assert invoice_loaded.invoice.ref_id == issued.ref_id
        assert invoice_loaded.subscription.ref_id == subscription.ref_id
        # What a license is signed as is not what is shown.
        assert not hasattr(invoice_loaded.invoice, "token")

    run_in_commerce_world(scenario)


def test_someone_elses_invoice_is_not_found() -> None:
    async def scenario(w: CommerceWorld) -> None:
        owner = await w.user()
        stranger = await w.user()
        subscription = await w.subscription(await w.customer(owner))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        # A user who has no customer at all gets the same answer.
        await w.customer(stranger)

        with pytest.raises(IssuedLicenseNotFoundError):
            await read_as(
                w,
                InvoiceLoadUseCase,
                stranger,
                InvoiceLoadArgs(ref_id=issued.ref_id),
            )

    run_in_commerce_world(scenario)
