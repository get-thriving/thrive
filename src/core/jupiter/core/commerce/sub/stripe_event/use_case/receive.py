"""Receive a delivery of Stripe's webhook."""

import logging

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.service.deliver_issued_licenses import (
    DeliverIssuedLicensesService,
)
from jupiter.core.commerce.service.reconcile_subscription import (
    ReconcileSubscriptionService,
)
from jupiter.core.commerce.service.refresh_subscription_mirror import (
    RefreshSubscriptionMirrorService,
)
from jupiter.core.commerce.service.revoke_issued_licenses import (
    RevokeIssuedLicensesService,
)
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.stripe_event.root import (
    StripeEvent,
    StripeEventAlreadyExistsError,
    StripeEventRepository,
)
from jupiter.core.commerce.sub.stripe_event.stripe_signature_header import (
    StripeSignatureHeader,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_outcome import (
    StripeWebhookOutcome,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_payload import (
    StripeWebhookPayload,
)
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

LOGGER = logging.getLogger(__name__)


@use_case_args
class ReceiveStripeWebhookArgs(UseCaseArgsBase):
    """Args for receiving a delivery of Stripe's webhook."""

    payload: StripeWebhookPayload
    signature: StripeSignatureHeader | None


@use_case_result
class ReceiveStripeWebhookResult(UseCaseResultBase):
    """Result of receiving a delivery of Stripe's webhook."""

    outcome: StripeWebhookOutcome


@secure_class
@guest_mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class ReceiveStripeWebhookUseCase(
    JupiterGuestMutationUseCase[ReceiveStripeWebhookArgs, ReceiveStripeWebhookResult]
):
    """Receive a delivery of Stripe's webhook, and act on the event in it, once.

    The webhooks service takes the delivery from Stripe and hands it over as it
    came, body and signature. There is no user: the signature is the
    authentication, and it is checked here, before anything is read from the body,
    so that this is safe to leave open to anyone who can reach the WebAPI. A
    delivery that isn't Stripe's is refused as invalid input.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe, mirror it, and reconcile it, which issues
    the licenses its payments are due, and emails a self-hosted buyer theirs. A refund is the exception: it revokes the
    license that was issued for the invoice it paid. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after all that was done, so that when anything fails the
    delivery fails too, and Stripe sends it again.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: ReceiveStripeWebhookArgs,
    ) -> ReceiveStripeWebhookResult:
        """Execute the command's action."""
        try:
            event = self._ports.stripe_client.construct_event(
                args.payload.as_bytes(),
                None if args.signature is None else args.signature.header_raw,
            )
        except StripeClient.InvalidSignatureError as err:
            LOGGER.warning("Refusing a Stripe webhook delivery with a bad signature")
            raise InputValidationError(
                "This delivery is not signed with the secret of the webhook endpoint"
            ) from err
        if event is None:
            # Genuine, but not of a type commerce acts on: nothing to do, and no
            # reason for Stripe to send it again.
            return ReceiveStripeWebhookResult(outcome=StripeWebhookOutcome.IGNORED)

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            already = await uow.get(StripeEventRepository).find_by_stripe_event_id(
                event.event_id
            )
        if already is not None:
            LOGGER.info("Stripe event %s was already handled", event.event_id)
            return ReceiveStripeWebhookResult(outcome=StripeWebhookOutcome.DUPLICATE)

        ctx = context.domain_context
        if event.subscription_id is not None:
            subscription = await RefreshSubscriptionMirrorService(
                self._ports.domain_storage_engine, self._ports.stripe_client
            ).do_it(ctx, event.subscription_id)
            if subscription is not None:
                await ReconcileSubscriptionService(
                    self._ports.domain_storage_engine,
                    self._ports.stripe_client,
                    self._global_properties.license_signing_key,
                ).do_it(ctx, subscription)
                # A self-hosted license is handed over by email. A failure here
                # fails the delivery, so that Stripe sends it again.
                await DeliverIssuedLicensesService(
                    self._ports.domain_storage_engine,
                    self._ports.email_sender,
                    self._ports.stripe_client,
                ).do_it(ctx, subscription)
        if event.charge_id is not None:
            refunded_invoice_id = (
                await self._ports.stripe_client.find_fully_refunded_invoice(
                    event.charge_id
                )
            )
            if refunded_invoice_id is not None:
                await RevokeIssuedLicensesService(
                    self._ports.domain_storage_engine
                ).do_it(ctx, refunded_invoice_id)

        try:
            async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(StripeEvent).create(
                    StripeEvent.new_stripe_event(
                        context.domain_context,
                        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                        stripe_event_id=event.event_id,
                        event_type=event.event_type,
                    )
                )
        except StripeEventAlreadyExistsError:
            # Two deliveries of it raced, and the other one won.
            return ReceiveStripeWebhookResult(outcome=StripeWebhookOutcome.DUPLICATE)
        return ReceiveStripeWebhookResult(outcome=StripeWebhookOutcome.HANDLED)
