"""Running commerce's use cases by hand in a ``CommerceWorld``, and what they buy."""

from types import SimpleNamespace
from typing import Any, cast

from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.sub.subscription.use_case.sync import (
    SyncSubscriptionsArgs,
    SyncSubscriptionsUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    SIGNING_KEY,
    CommerceWorld,
    context_at,
    invoice,
)
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterLoggedInMutationContext,
)
from jupiter.core.users.root import User

SELF_HOSTED_SUBSCRIPTION_ID = StripeSubscriptionId("sub_SelfHosted")


def commerce_ports(w: CommerceWorld) -> Any:  # type: ignore[explicit-any]
    """The ports of a use case: the world's storage, its Stripe and its email."""
    return SimpleNamespace(
        domain_storage_engine=w.engine,
        stripe_client=w.stripe,
        email_sender=w.email,
    )


def guest_mutation_use_case(use_case_cls: Any, w: CommerceWorld) -> Any:  # type: ignore[explicit-any]
    """A ``use_case_cls`` with the ports of the world, and nothing else set up."""
    use_case = object.__new__(use_case_cls)
    use_case._ports = commerce_ports(w)
    return use_case


def logged_in_at_now(user: User) -> JupiterLoggedInMutationContext:
    """The context of a mutation by ``user`` at ``NOW``."""
    return JupiterLoggedInMutationContext(
        domain_context=context_at(NOW),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def readonly_for(user: User) -> Any:  # type: ignore[explicit-any]
    """The context of a read by ``user``."""
    return SimpleNamespace(
        auth_token=SimpleNamespace(), user=user, workspace=SimpleNamespace()
    )


async def read_as(  # type: ignore[explicit-any]
    w: CommerceWorld, use_case_cls: Any, user: User, args: Any
) -> Any:
    """What the read ``use_case_cls`` gives ``user`` for ``args``."""
    use_case = object.__new__(use_case_cls)
    return await use_case._perform_transactional_read(w.uow, readonly_for(user), args)


def sync_use_case(w: CommerceWorld) -> Any:  # type: ignore[explicit-any]
    """The cron that syncs subscriptions, over the world, signing with the tests' key."""
    use_case = object.__new__(SyncSubscriptionsUseCase)
    use_case._ports = cast(Any, commerce_ports(w))  # type: ignore[misc]
    use_case._global_properties = cast(  # type: ignore[misc]
        Any, SimpleNamespace(license_signing_key=SIGNING_KEY)
    )
    return use_case


async def sync(w: CommerceWorld) -> None:
    """Run the cron that syncs subscriptions, at ``NOW``."""
    await sync_use_case(w)._execute(
        JupiterBackgroundMutationContext(domain_context=context_at(NOW)),
        SyncSubscriptionsArgs(),
    )


async def self_hosted_purchase(
    w: CommerceWorld,
    *,
    licensee: str | None = "The Smiths",
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
) -> Subscription:
    """Someone with no account who bought a license, and a year they paid for."""
    subscription = await w.subscription(
        await w.customer(None),
        PriceLookupKey.SELFHOSTED_YEARLY,
        stripe_id=SELF_HOSTED_SUBSCRIPTION_ID,
        status=status,
        licensee=licensee,
    )
    w.stripe.open_subscription_ids = [SELF_HOSTED_SUBSCRIPTION_ID]
    w.stripe.invoices = [
        invoice(1, 0, 365, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))
    ]
    return subscription


def renewal() -> StripeInvoiceSnapshot:
    """The invoice of the second year of the self-hosted purchase."""
    return invoice(2, 365, 730, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))
