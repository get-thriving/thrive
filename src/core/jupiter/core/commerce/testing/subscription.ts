// What commerce knows of a user's subscription, as the WebUI gets it
// (ADR 0027).
import type { SubscriptionSummary } from "@jupiter/webapi-client";
import {
  LicenseChannel,
  PriceLookupKey,
  SubscriptionStatus,
} from "@jupiter/webapi-client";

/** A monthly hosted subscription, in a status. */
export function aSubscription(
  status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
  overrides: Partial<SubscriptionSummary> = {},
): SubscriptionSummary {
  return {
    ref_id: "1",
    stripe_subscription_id: "sub_1",
    channel: LicenseChannel.HOSTED,
    price_lookup_key: PriceLookupKey.HOSTED_MONTHLY,
    status,
    current_period_end: "2026-07-15T00:00:00Z",
    cancel_at_period_end: false,
    licensee_name: null,
    last_synced_at: "2026-06-15T00:00:00Z",
    ...overrides,
  } as SubscriptionSummary;
}
