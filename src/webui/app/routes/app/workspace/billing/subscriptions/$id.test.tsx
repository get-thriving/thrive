import { screen } from "@testing-library/react";
import { aSubscription } from "@jupiter/core/commerce/testing/subscription";
import { anInvoice } from "@jupiter/core/commerce/testing/invoice";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/billing/subscriptions/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/billing/subscriptions/s";
const PARAMS = { id: "s" };

describe("a subscription", () => {
  it("loads it", async () => {
    apiClient.commerce.subscriptionLoad.mockResolvedValue({
      subscription: { ref_id: "s" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      subscription: { ref_id: "s" },
    });
    expect(apiClient.commerce.subscriptionLoad).toHaveBeenCalledWith({
      ref_id: "s",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.commerce.subscriptionLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the page of a subscription, shown", () => {
  function showSubscription(
    subscription: Record<string, unknown>,
    invoices: unknown[],
  ) {
    return renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/billing/subscriptions/:id",
      loaderData: {
        subscription: aSubscription(undefined, {
          ref_id: "s",
          ...subscription,
        }),
        invoices,
      },
    });
  }

  it("shows the subscription and what was paid for it", async () => {
    showSubscription({ licensee_name: "Ada" }, [
      anInvoice(),
      anInvoice({ ref_id: "2", revoked_at: "2026-06-20T00:00:00Z" }),
    ]);

    expect(await screen.findByDisplayValue("Hosted, monthly")).toBeTruthy();
    expect(screen.getByDisplayValue("Ada")).toBeTruthy();
    expect(screen.getByLabelText("Renews")).toBeTruthy();
    expect(screen.getByText("Paid")).toBeTruthy();
    expect(screen.getByText("Refunded")).toBeTruthy();
  });

  it("shows one that ends, for no one named, with nothing paid", async () => {
    showSubscription({ cancel_at_period_end: true }, []);

    expect(await screen.findByLabelText("Ends")).toBeTruthy();
    expect(screen.getByDisplayValue("—")).toBeTruthy();
    expect(screen.getByText("Nothing has been paid for yet.")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/billing/subscriptions/:id",
    error: "There was an error loading the subscription! Please try again!",
  });
});
