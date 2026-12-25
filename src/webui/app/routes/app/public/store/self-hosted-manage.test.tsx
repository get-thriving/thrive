import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderWithProviders } from "@jupiter/core/testing/render";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/public/store/self-hosted-manage";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const { globalProperties } = vi.hoisted(() => ({
  globalProperties: { commerceBackend: "stripe" },
}));

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com/" },
}));

const PATH = "/app/public/store/self-hosted/manage";

describe("managing a self-hosted subscription", () => {
  it("goes to Stripe's login for it", async () => {
    apiClient.commerce.loadSelfHostedPortal.mockResolvedValue({
      login_url: "https://billing.stripe.example/login",
    } as never);

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "https://billing.stripe.example/login",
    );
  });

  it("fails where Stripe's login is not set up", async () => {
    apiClient.commerce.loadSelfHostedPortal.mockRejectedValue(
      makeApiError(406),
    );

    await expect(page.loader(loaderArgs(PATH))).rejects.toBeInstanceOf(
      Response,
    );
  });

  describe("where nothing is sold", () => {
    beforeEach(() => {
      globalProperties.commerceBackend = "none";
    });

    afterEach(() => {
      globalProperties.commerceBackend = "stripe";
    });

    it("is not there", async () => {
      await expect(page.loader(loaderArgs(PATH))).rejects.toMatchObject({
        status: 404,
      });
    });
  });
});

describe("the route's page", () => {
  it("draws nothing: the route only answers what posts to it", () => {
    const { container } = renderWithProviders(<page.default />);

    expect(container.textContent).toBe("");
  });
});

describe("managing the subscription, shown", () => {
  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error finding your subscription! Please try again!",
  });
});
