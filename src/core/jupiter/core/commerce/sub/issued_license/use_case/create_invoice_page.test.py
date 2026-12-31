"""Tests for the page at Stripe of one of a user's invoices."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.commerce.sub.issued_license.root import IssuedLicenseNotFoundError
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.issued_license.use_case.create_invoice_page import (
    CreateInvoicePageArgs,
    CreateInvoicePageUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    OneUnitOfWorkEngine,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import readonly_for
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _invoice_page(w: CommerceWorld, user: User, ref_id: EntityId) -> Any:
    use_case = object.__new__(CreateInvoicePageUseCase)
    use_case._ports = SimpleNamespace(  # type: ignore[misc, assignment]
        domain_storage_engine=OneUnitOfWorkEngine(w.uow), stripe_client=w.stripe
    )
    return await use_case._perform_mutation(
        NoOpProgressReporter(),
        cast(Any, readonly_for(user)),
        CreateInvoicePageArgs(ref_id=ref_id),
    )


def test_an_invoice_has_a_page_at_stripe_for_its_owner() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]

        result = await _invoice_page(w, user, issued.ref_id)

        assert str(result.url) == "https://invoice.stripe.test/i/in_1"

    run_in_commerce_world(scenario)


def test_someone_elses_invoice_has_no_page_and_stripe_is_not_asked() -> None:
    async def scenario(w: CommerceWorld) -> None:
        owner = await w.user()
        stranger = await w.user()
        subscription = await w.subscription(await w.customer(owner))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        await w.customer(stranger)
        asked_before = w.stripe.asked_of_stripe

        with pytest.raises(IssuedLicenseNotFoundError):
            await _invoice_page(w, stranger, issued.ref_id)

        assert w.stripe.asked_of_stripe == asked_before

    run_in_commerce_world(scenario)


def test_an_invoice_stripe_has_no_page_for_says_so() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        w.stripe.invoices_without_a_page = {StripeInvoiceId("in_1")}

        with pytest.raises(InputValidationError, match="no page"):
            await _invoice_page(w, user, issued.ref_id)

    run_in_commerce_world(scenario)
