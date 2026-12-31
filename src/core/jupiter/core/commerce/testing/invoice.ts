// What commerce knows of a payment for a subscription, as the WebUI gets it
// (ADR 0027).
import type { InvoiceSummary } from "@jupiter/webapi-client";
import { LicenseChannel } from "@jupiter/webapi-client";

/** A paid month of the subscription `aSubscription` makes. */
export function anInvoice(
  overrides: Partial<InvoiceSummary> = {},
): InvoiceSummary {
  return {
    ref_id: "1",
    subscription_ref_id: "1",
    stripe_invoice_id: "in_1",
    channel: LicenseChannel.HOSTED,
    seats: 1,
    starts_at: "2026-06-15T00:00:00Z",
    ends_at: "2026-07-15T00:00:00Z",
    revoked_at: null,
    issued_time: "2026-06-15T00:00:00Z",
    ...overrides,
  } as InvoiceSummary;
}
