import { screen } from "@testing-library/react";
import { aSubscription } from "@jupiter/core/commerce/testing/subscription";
import { anInvoice } from "@jupiter/core/commerce/testing/invoice";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { PriceLookupKey } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/billing";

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

    expect(await page.loader(loaderArgs(PATH))).toEqual({ subscriptions: [] });
  });

  it.each([
    ["subscribe-monthly", PriceLookupKey.HOSTED_MONTHLY],
    ["subscribe-yearly", PriceLookupKey.HOSTED_YEARLY],
  ])(
    "does %s by going to Stripe's checkout, and back here",
    async (intent, price) => {
      await expectPost(page.action, {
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
    await expectPost(page.action, {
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
      await page.action(actionArgs(PATH, { intent: "manage-billing" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the billing page, shown", () => {
  function showBilling(path: string, rest: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: PATH,
      loaderData: {
        customer: { email: "ada@example.com" },
        subscriptions: [
          aSubscription(),
          aSubscription(undefined, {
            ref_id: "2",
            price_lookup_key: PriceLookupKey.HOSTED_YEARLY,
            cancel_at_period_end: true,
          }),
        ],
        invoices: [
          anInvoice(),
          anInvoice({ ref_id: "2", revoked_at: "2026-06-20T00:00:00Z" }),
        ],
        ...rest,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows who is billed, the subscriptions and the invoices", async () => {
    showBilling(PATH);

    expect(await screen.findByDisplayValue("ada@example.com")).toBeTruthy();
    expect(screen.getByText("Hosted, monthly")).toBeTruthy();
    expect(screen.getByText(/^Renews/u)).toBeTruthy();
    expect(screen.getByText(/^Ends/u)).toBeTruthy();
    expect(screen.getByText("Refunded")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Hosted, yearly/u }),
    ).toHaveAttribute("href", "/app/workspace/billing/subscriptions/2");
  });

  it("says when there is nothing yet, and no email for the customer", async () => {
    showBilling(PATH, {
      customer: { email: null },
      subscriptions: [],
      invoices: [],
    });

    expect(await screen.findByDisplayValue("—")).toBeTruthy();
    expect(screen.getByText("There is no subscription yet.")).toBeTruthy();
    expect(screen.getByText("Nothing has been paid for yet.")).toBeTruthy();
  });

  it("shows no customer before one is made", async () => {
    showBilling(PATH, { customer: null });

    expect(await screen.findByText("Hosted, monthly")).toBeTruthy();
    expect(screen.queryByText("Billed to")).toBeNull();
  });

  it.each([
    ["success", /Your payment went through/u],
    ["canceled", /Nothing was charged/u],
  ])("says how a checkout that ended in %s went", async (checkout, says) => {
    showBilling(`${PATH}?checkout=${checkout}`);

    expect(await screen.findByText(says)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading billing! Please try again!",
  });
});

describe("loading the billing page, failing", () => {
  it("passes on what the WebAPI refused", async () => {
    apiClient.commerce.loadBilling.mockRejectedValue(makeApiError(500));

    await expect(page.loader(loaderArgs(PATH))).rejects.toMatchObject({
      status: 500,
    });
  });
});
