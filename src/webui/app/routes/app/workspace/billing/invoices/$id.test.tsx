import { screen } from "@testing-library/react";
import { aSubscription } from "@jupiter/core/commerce/testing/subscription";
import { anInvoice } from "@jupiter/core/commerce/testing/invoice";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/billing/invoices/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/billing/invoices/i";
const PARAMS = { id: "i" };

describe("an invoice", () => {
  it("loads it with the link to Stripe's page for it", async () => {
    apiClient.commerce.invoiceLoad.mockResolvedValue({
      invoice: { ref_id: "i" },
    } as never);
    apiClient.commerce.createInvoicePage.mockResolvedValue({
      url: "https://invoice.stripe.example/i",
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      invoice: { ref_id: "i" },
      invoicePageUrl: "https://invoice.stripe.example/i",
    });
  });

  it("still shows the invoice when Stripe gives no page for it", async () => {
    const quiet = vi
      .spyOn(console, "error")
      .mockImplementation(() => undefined);
    apiClient.commerce.invoiceLoad.mockResolvedValue({
      invoice: { ref_id: "i" },
    } as never);
    apiClient.commerce.createInvoicePage.mockRejectedValue(makeApiError(500));

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      invoice: { ref_id: "i" },
      invoicePageUrl: null,
    });
    quiet.mockRestore();
  });

  it("is not found for an invoice that is not there", async () => {
    apiClient.commerce.invoiceLoad.mockRejectedValue(makeApiError(404));
    apiClient.commerce.createInvoicePage.mockResolvedValue({
      url: "x",
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the page of an invoice, shown", () => {
  function showInvoice(
    invoice: Record<string, unknown>,
    invoicePageUrl: string | null,
  ) {
    return renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/billing/invoices/:id",
      loaderData: {
        invoice: anInvoice({ ref_id: "i", ...invoice }),
        subscription: aSubscription(),
        invoicePageUrl,
      },
    });
  }

  it("shows a paid invoice, with a link to Stripe's page for it", async () => {
    showInvoice({}, "https://invoice.stripe.example/i");

    expect(await screen.findByDisplayValue("Paid")).toBeTruthy();
    expect(screen.getByDisplayValue("in_1")).toBeTruthy();
    expect(screen.getByRole("link", { name: "View invoice" })).toHaveAttribute(
      "href",
      "https://invoice.stripe.example/i",
    );
    expect(
      screen.getByRole("link", { name: "Hosted, monthly" }),
    ).toHaveAttribute("href", "/app/workspace/billing/subscriptions/1");
  });

  it("shows a refunded invoice Stripe gives no page for", async () => {
    showInvoice({ revoked_at: "2026-06-20T00:00:00Z" }, null);

    expect(await screen.findByDisplayValue(/^Refunded on/u)).toBeTruthy();
    expect(screen.getByText(/can't be fetched from Stripe/u)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/billing/invoices/:id",
    error: "There was an error loading the invoice! Please try again!",
  });
});
