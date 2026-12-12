"""Read the open subscriptions from Stripe again, and reconcile them."""

import logging

from jupiter.core.commerce.service.deliver_issued_licenses import (
    DeliverIssuedLicensesService,
)
from jupiter.core.commerce.service.reconcile_subscription import (
    ReconcileSubscriptionService,
)
from jupiter.core.commerce.service.refresh_subscription_mirror import (
    RefreshSubscriptionMirrorService,
)
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.framework.use_case import background_mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args

LOGGER = logging.getLogger(__name__)


@use_case_args
class SyncSubscriptionsArgs(UseCaseArgsBase):
    """Args for the sync-subscriptions cron."""


@background_mutation_use_case("0 * * * *")
class SyncSubscriptionsUseCase(
    JupiterBackgroundMutationUseCase[SyncSubscriptionsArgs, None]
):
    """Mirror and reconcile every subscription that is not canceled, every hour.

    The webhook does this for one subscription when Stripe says something
    changed. This is what catches anything it missed: a delivery that kept
    failing until Stripe gave up, or a renewal while the service was down.
    Reconciling is idempotent, so what the webhook already did is not done twice.
    Emailing the licenses of self-hosted buyers is retried here too, for the ones
    whose email failed.

    One subscription failing must not keep the others from being looked at, so
    each is tried on its own, and the failure is logged.
    """

    async def _execute(
        self,
        context: JupiterBackgroundMutationContext,
        args: SyncSubscriptionsArgs,
    ) -> None:
        """Execute the command's action."""
        ctx = context.domain_context
        refresh = RefreshSubscriptionMirrorService(
            self._ports.domain_storage_engine, self._ports.stripe_client
        )
        reconcile = ReconcileSubscriptionService(
            self._ports.domain_storage_engine,
            self._ports.stripe_client,
            self._global_properties.license_signing_key,
        )
        deliver = DeliverIssuedLicensesService(
            self._ports.domain_storage_engine,
            self._ports.email_sender,
            self._ports.stripe_client,
        )

        subscription_ids = await self._ports.stripe_client.list_open_subscription_ids()
        LOGGER.info("sync_subscriptions starting count=%d", len(subscription_ids))
        issued = 0
        failed = 0
        for subscription_id in subscription_ids:
            try:
                subscription = await refresh.do_it(ctx, subscription_id)
                if subscription is None:
                    continue
                issued += len(await reconcile.do_it(ctx, subscription))
                # Also what an earlier email failed to send.
                await deliver.do_it(ctx, subscription)
            except Exception:
                failed += 1
                LOGGER.exception(
                    "sync_subscriptions could not sync subscription %s",
                    subscription_id,
                )
        LOGGER.info(
            "sync_subscriptions finished count=%d issued=%d failed=%d",
            len(subscription_ids),
            issued,
            failed,
        )
