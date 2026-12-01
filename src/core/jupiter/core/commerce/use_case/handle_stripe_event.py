"""Handle an event Stripe pushed to the webhook."""

import logging

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.service.refresh_subscription_mirror import (
    RefreshSubscriptionMirrorService,
)
from jupiter.core.commerce.stripe_event.root import (
    StripeEvent,
    StripeEventAlreadyExistsError,
    StripeEventRepository,
)
from jupiter.core.commerce.stripe_event_id import StripeEventId
from jupiter.core.commerce.stripe_event_type import (
    HANDLED_STRIPE_EVENT_TYPES,
    StripeEventType,
)
from jupiter.core.commerce.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

LOGGER = logging.getLogger(__name__)


@use_case_args
class HandleStripeEventArgs(UseCaseArgsBase):
    """Args for handling an event of Stripe."""

    event_id: StripeEventId
    event_type: StripeEventType
    subscription_id: StripeSubscriptionId | None
    invoice_id: StripeInvoiceId | None


@use_case_result
class HandleStripeEventResult(UseCaseResultBase):
    """Result of handling an event of Stripe."""

    # It was already handled, so nothing was done.
    was_duplicate: bool


class HandleStripeEventUseCase(
    JupiterBackgroundMutationUseCase[HandleStripeEventArgs, HandleStripeEventResult]
):
    """Handle an event Stripe pushed to the webhook, once.

    The webhook route calls this after it has checked the signature. It is not
    an RPC and has no schedule of its own: it is a background use case so that
    it runs with no user, and so that nothing exposes it.

    An event only says that something changed, so the work is always to read the
    subscription it names from Stripe and mirror it. An event that was already
    handled does nothing, as Stripe delivers some more than once. It is marked
    handled only after the mirror was brought up to date, so that when anything
    fails the delivery fails too, and Stripe sends it again.
    """

    async def _execute(
        self,
        context: JupiterBackgroundMutationContext,
        args: HandleStripeEventArgs,
    ) -> HandleStripeEventResult:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            already = await uow.get(StripeEventRepository).find_by_stripe_event_id(
                args.event_id
            )
        if already is not None:
            LOGGER.info("Stripe event %s was already handled", args.event_id)
            return HandleStripeEventResult(was_duplicate=True)

        if args.event_type in HANDLED_STRIPE_EVENT_TYPES:
            if args.subscription_id is not None:
                await RefreshSubscriptionMirrorService(
                    self._ports.domain_storage_engine, self._ports.stripe_client
                ).do_it(context.domain_context, args.subscription_id)
        else:
            LOGGER.info(
                "Ignoring Stripe event %s of type %s", args.event_id, args.event_type
            )

        try:
            async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(StripeEvent).create(
                    StripeEvent.new_stripe_event(
                        context.domain_context,
                        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                        stripe_event_id=args.event_id,
                        event_type=args.event_type,
                    )
                )
        except StripeEventAlreadyExistsError:
            # Two deliveries of it raced, and the other one won.
            return HandleStripeEventResult(was_duplicate=True)
        return HandleStripeEventResult(was_duplicate=False)
