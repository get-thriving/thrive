"""Tests for a self-hosted buyer having their license emailed again."""

from typing import Any

from jupiter.core.commerce.sub.issued_license.use_case.email_my_license import (
    COOLDOWN_MINUTES,
    EmailMyLicenseArgs,
    EmailMyLicenseUseCase,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    CommerceWorld,
    context_at,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import (
    guest_mutation_use_case,
    renewal,
    self_hosted_purchase,
    sync,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import JupiterGuestMutationContext
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _email_me(w: CommerceWorld, address: str, at: Timestamp = NOW) -> Any:
    use_case = guest_mutation_use_case(EmailMyLicenseUseCase, w)
    return await use_case._execute(
        NoOpProgressReporter(),
        JupiterGuestMutationContext(auth_token=None, domain_context=context_at(at)),
        EmailMyLicenseArgs(email_address=EmailAddress(address)),
    )


def test_a_buyer_can_have_their_license_emailed_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]

        await _email_me(w, "ada@example.com")

        assert len(w.email.sent) == 1
        assert w.email.sent[0].to == "ada@example.com"
        assert w.email.sent[0].attachments[0].text == str(issued.token)
        assert (await w.all_issued())[0].last_emailed_at == NOW

    run_in_commerce_world(scenario)


def test_the_license_goes_to_the_address_on_record_whatever_the_case_asked_for() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        await w.reconcile(subscription)

        await _email_me(w, "ADA@example.com")

        assert [message.to for message in w.email.sent] == ["ada@example.com"]

    run_in_commerce_world(scenario)


def test_the_latest_license_is_the_one_emailed_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        w.stripe.invoices.append(renewal())
        issued = await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        latest = max(issued, key=lambda i: i.ends_at)
        assert w.email.sent[0].attachments[0].text == str(latest.token)

    run_in_commerce_world(scenario)


def test_an_address_that_is_nobodys_gets_nothing_and_the_same_answer() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        await w.reconcile(subscription)

        stranger = await _email_me(w, "stranger@example.com")
        customer = await _email_me(w, "ada@example.com")

        assert w.email.sent[0].to == "ada@example.com"
        assert len(w.email.sent) == 1
        assert stranger == customer

    run_in_commerce_world(scenario)


def test_a_subscription_that_is_over_is_not_emailed_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w, status=SubscriptionStatus.CANCELED)
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_a_hosted_subscription_is_not_emailed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_a_revoked_license_is_not_emailed_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_asking_again_straight_away_sends_nothing_more_until_the_cooldown_is_over() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")
        await _email_me(w, "ada@example.com", at=NOW.add_minutes(COOLDOWN_MINUTES - 1))
        assert len(w.email.sent) == 1

        await _email_me(w, "ada@example.com", at=NOW.add_minutes(COOLDOWN_MINUTES + 1))
        assert len(w.email.sent) == 2

    run_in_commerce_world(scenario)


def test_a_license_that_was_just_delivered_is_not_sent_again_by_asking() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)
        await sync(w)
        assert len(w.email.sent) == 1

        await _email_me(w, "ada@example.com")

        assert len(w.email.sent) == 1

    run_in_commerce_world(scenario)


def test_a_failure_to_send_is_not_shown_to_whoever_asked() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        await w.reconcile(subscription)
        w.email.failing = True

        result = await _email_me(w, "ada@example.com")

        assert result is not None
        assert (await w.all_issued())[0].last_emailed_at is None

    run_in_commerce_world(scenario)
