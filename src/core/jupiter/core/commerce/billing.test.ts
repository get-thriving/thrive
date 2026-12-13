import {
  type Access,
  AccessState,
  LicenseChannel,
  PriceLookupKey,
  type SubscriptionSummary,
  SubscriptionStatus,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { billingNextStep } from "#/core/commerce/billing";

function access(state: AccessState): Access {
  return {
    state,
    ends_at: null,
    seats: 1,
    licensee_name: null,
    license_ref_id: null,
  };
}

function subscription(
  status: SubscriptionStatus,
  cancelAtPeriodEnd = false,
): SubscriptionSummary {
  return {
    ref_id: "1",
    stripe_subscription_id: "sub_1",
    channel: LicenseChannel.HOSTED,
    price_lookup_key: PriceLookupKey.HOSTED_MONTHLY,
    status,
    current_period_end: "2026-02-10T00:00:00Z",
    cancel_at_period_end: cancelAtPeriodEnd,
    licensee_name: null,
    last_synced_at: "2026-01-10T00:00:00Z",
  };
}

describe("billingNextStep", () => {
  it("only manages a license that is paid for", () => {
    expect(billingNextStep(access(AccessState.LICENSED), []).kind).toBe(
      "manage",
    );
  });

  it("only manages a subscription that is paying, even before the license shows up", () => {
    const step = billingNextStep(access(AccessState.TRIAL), [
      subscription(SubscriptionStatus.ACTIVE),
    ]);

    expect(step.kind).toBe("manage");
  });

  it("says a subscription that is ending is ending", () => {
    const step = billingNextStep(access(AccessState.LICENSED), [
      subscription(SubscriptionStatus.ACTIVE, true),
    ]);

    expect(step.kind).toBe("manage");
    expect(step.text).toContain("will end");
  });

  it("sends a failed payment to be fixed, not to a second subscription", () => {
    for (const status of [
      SubscriptionStatus.PAST_DUE,
      SubscriptionStatus.UNPAID,
      SubscriptionStatus.INCOMPLETE,
    ]) {
      expect(
        billingNextStep(access(AccessState.GRACE), [subscription(status)]).kind,
      ).toBe("fix-payment");
    }
  });

  it("invites a trial, a grace and a read-only account to subscribe", () => {
    for (const state of [
      AccessState.TRIAL,
      AccessState.GRACE,
      AccessState.READ_ONLY,
    ]) {
      expect(billingNextStep(access(state), []).kind).toBe("subscribe");
    }
  });

  it("invites someone whose subscription ended to subscribe again", () => {
    const step = billingNextStep(access(AccessState.READ_ONLY), [
      subscription(SubscriptionStatus.CANCELED),
    ]);

    expect(step.kind).toBe("subscribe");
    expect(step.text).toContain("again");
  });

  it("never invites to pay in the store apps", () => {
    const steps = [
      billingNextStep(access(AccessState.TRIAL), []),
      billingNextStep(access(AccessState.GRACE), []),
      billingNextStep(access(AccessState.GRACE), [
        subscription(SubscriptionStatus.CANCELED),
      ]),
      billingNextStep(access(AccessState.READ_ONLY), []),
      billingNextStep(access(AccessState.READ_ONLY), [
        subscription(SubscriptionStatus.CANCELED),
      ]),
      billingNextStep(access(AccessState.GRACE), [
        subscription(SubscriptionStatus.PAST_DUE),
      ]),
      billingNextStep(access(AccessState.LICENSED), []),
      billingNextStep(undefined, []),
    ];

    for (const step of steps) {
      expect(step.storeAppText).not.toMatch(/subscribe|update|pay |web/i);
    }
  });

  it("invites when there is no information", () => {
    expect(billingNextStep(undefined, []).kind).toBe("subscribe");
    expect(billingNextStep(null, []).kind).toBe("subscribe");
  });
});
