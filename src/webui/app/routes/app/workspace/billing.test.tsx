// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { PriceLookupKey } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/billing";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com/" },
}));

const PATH = "/app/workspace/billing";
const BILLING = "https://app.example.com/app/workspace/billing";

describe("the billing page", () => {
  it("loads the subscription, the invoices and the prices", async () => {
    apiClient.commerce.loadBilling.mockResolvedValue({
      subscriptions: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({ subscriptions: [] });
  });

  it.each([
    ["subscribe-monthly", PriceLookupKey.HOSTED_MONTHLY],
    ["subscribe-yearly", PriceLookupKey.HOSTED_YEARLY],
  ])(
    "does %s by going to Stripe's checkout, and back here",
    async (intent, price) => {
      await expectPost(action, {
        path: PATH,
        form: { intent },
        calls: "commerce.createCheckoutSession",
        with: {
          price_lookup_key: price,
          success_url: `${BILLING}?checkout=success`,
          cancel_url: `${BILLING}?checkout=canceled`,
          portal_return_url: BILLING,
        },
        returns: { url: "https://checkout.stripe.example/s" },
        to: "https://checkout.stripe.example/s",
      });
    },
  );

  it("goes to Stripe's billing portal to manage the subscription", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "manage-billing" },
      calls: "commerce.createPortalSession",
      with: { return_url: BILLING },
      returns: { url: "https://portal.stripe.example/p" },
      to: "https://portal.stripe.example/p",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.commerce.createPortalSession.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "No customer yet")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "manage-billing" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
