import {
  type Access,
  AccessState,
  BillingInterval,
  PriceLookupKey,
  type SubscriptionSummary,
  SubscriptionStatus,
} from "@jupiter/webapi-client";

export function subscriptionStatusName(status: SubscriptionStatus): string {
  switch (status) {
    case SubscriptionStatus.ACTIVE:
      return "Active";
    case SubscriptionStatus.TRIALING:
      return "Trialing";
    case SubscriptionStatus.PAST_DUE:
      return "Payment failed";
    case SubscriptionStatus.UNPAID:
      return "Unpaid";
    case SubscriptionStatus.INCOMPLETE:
      return "Waiting for payment";
    case SubscriptionStatus.INCOMPLETE_EXPIRED:
      return "Never paid";
    case SubscriptionStatus.PAUSED:
      return "Paused";
    case SubscriptionStatus.CANCELED:
      return "Canceled";
  }
}

export function billingIntervalName(interval: BillingInterval): string {
  switch (interval) {
    case BillingInterval.MONTHLY:
      return "Monthly";
    case BillingInterval.YEARLY:
      return "Yearly";
  }
}

/** How often a price bills, which is the same as in `PriceLookupKey`. */
export function priceInterval(priceLookupKey: PriceLookupKey): BillingInterval {
  return priceLookupKey === PriceLookupKey.HOSTED_MONTHLY
    ? BillingInterval.MONTHLY
    : BillingInterval.YEARLY;
}

export function priceName(priceLookupKey: PriceLookupKey): string {
  switch (priceLookupKey) {
    case PriceLookupKey.HOSTED_MONTHLY:
      return "Hosted, monthly";
    case PriceLookupKey.HOSTED_YEARLY:
      return "Hosted, yearly";
    case PriceLookupKey.SELFHOSTED_YEARLY:
      return "Self-hosted, yearly";
  }
}

/** Where a subscription is, as the user would put it. */
export function subscriptionSummaryLine(subscription: SubscriptionSummary) {
  const name = priceName(subscription.price_lookup_key);
  return `${name}, ${subscriptionStatusName(subscription.status).toLowerCase()}`;
}

/** Whether Stripe is taking payments for it, or about to. */
export function isPaying(subscription: SubscriptionSummary): boolean {
  return (
    subscription.status === SubscriptionStatus.ACTIVE ||
    subscription.status === SubscriptionStatus.TRIALING
  );
}

/** Whether a payment of it did not go through, which the customer can fix. */
export function needsPayment(subscription: SubscriptionSummary): boolean {
  return (
    subscription.status === SubscriptionStatus.PAST_DUE ||
    subscription.status === SubscriptionStatus.UNPAID ||
    subscription.status === SubscriptionStatus.INCOMPLETE
  );
}

/**
 * What the user does about billing: nothing but manage it, fix a payment that
 * failed, or subscribe.
 *
 * `text` says what to do, for the web. `storeAppText` only says where things
 * stand, for the store apps (iOS and Android): their rules forbid buttons,
 * links and wording that send people to pay anywhere but the store, so they
 * get no call to subscribe, to pay or to go to the web (ADR 0024).
 */
export type BillingNextStep =
  /** There is a license or a subscription in force: all there is is managing it. */
  | { kind: "manage"; text: string; storeAppText: string }
  /** A payment failed: Stripe's portal is where to update the card. */
  | { kind: "fix-payment"; text: string; storeAppText: string }
  /** There is nothing paid for, or no longer: subscribe. */
  | { kind: "subscribe"; text: string; storeAppText: string };

/**
 * Works out what to offer. A license in force that is paid for, or a
 * subscription that is paying, leaves only managing it, so there is no way to
 * buy a second one by accident. Anything else is an invitation to subscribe,
 * which says why: the trial, the license that ran out, the subscription that
 * ended. A payment that failed has its own, since that is fixed in the portal
 * and not with a new subscription.
 *
 * Dates are left out of the texts, as they depend on the time zone of whoever
 * is looking, and the page shows them next to them.
 */
export function billingNextStep(
  access: Access | null | undefined,
  subscriptions: SubscriptionSummary[],
): BillingNextStep {
  const paying = subscriptions.find(isPaying);
  if (access?.state === AccessState.LICENSED || paying !== undefined) {
    const text =
      paying?.cancel_at_period_end === true
        ? "Your subscription will end at the end of the period you paid for."
        : "Your subscription is active.";
    return { kind: "manage", text, storeAppText: text };
  }

  if (subscriptions.some(needsPayment)) {
    return {
      kind: "fix-payment",
      text: "The last payment did not go through. Update how you pay to keep your subscription.",
      storeAppText: "The last payment did not go through.",
    };
  }

  const hadOne = subscriptions.length > 0;
  switch (access?.state) {
    case AccessState.TRIAL:
      return {
        kind: "subscribe",
        text: "You are on a trial. Subscribe to keep going when it ends.",
        storeAppText: "You are on a trial.",
      };
    case AccessState.GRACE:
      return {
        kind: "subscribe",
        text: hadOne
          ? "Your subscription has ended and you are in a grace period. Subscribe again to keep going."
          : "Your license has run out and you are in a grace period. Subscribe to keep going.",
        storeAppText: hadOne
          ? "Your subscription has ended and you are in a grace period."
          : "Your license has run out and you are in a grace period.",
      };
    case AccessState.READ_ONLY:
      return {
        kind: "subscribe",
        text: hadOne
          ? "Your subscription has ended, so nothing can be added or changed. Subscribe again to carry on."
          : "There is no license, so nothing can be added or changed. Subscribe to carry on.",
        storeAppText: hadOne
          ? "Your subscription has ended, so nothing can be added or changed."
          : "There is no license, so nothing can be added or changed.",
      };
    default:
      return {
        kind: "subscribe",
        text: "Subscribe to get going.",
        storeAppText: "There is no subscription.",
      };
  }
}
