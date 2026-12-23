// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/billing/invoices/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
