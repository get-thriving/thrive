import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { SelfHostedCheckoutState } from "@jupiter/webapi-client";

import * as page from "~/routes/app/public/store/self-hosted-success";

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

const PATH = "/app/public/store/self-hosted/success";

describe("coming back from buying a self-hosted license", () => {
  it.each(["", "?session_id=%20"])(
    "finds nothing without a checkout: %j",
    async (query) => {
      expect(await page.loader(loaderArgs(`${PATH}${query}`))).toEqual({
        found: false,
      });
      expect(
        apiClient.commerce.loadSelfHostedCheckoutResult,
      ).not.toHaveBeenCalled();
    },
  );

  it("shows how the checkout went, with the license once it is made", async () => {
    apiClient.commerce.loadSelfHostedCheckoutResult.mockResolvedValue({
      state: "licensed",
      license_file: { name: "thrive.license", text: "lic" },
    } as never);

    expect(
      await page.loader(loaderArgs(`${PATH}?session_id=%20cs_1%20`)),
    ).toEqual({
      found: true,
      state: "licensed",
      licenseFile: { name: "thrive.license", text: "lic" },
    });
    expect(
      apiClient.commerce.loadSelfHostedCheckoutResult,
    ).toHaveBeenCalledWith({
      checkout_session_id: "cs_1",
    });
  });

  it("shows no license while it is being made", async () => {
    apiClient.commerce.loadSelfHostedCheckoutResult.mockResolvedValue({
      state: "paying",
    } as never);

    expect(
      await page.loader(loaderArgs(`${PATH}?session_id=cs_1`)),
    ).toMatchObject({
      licenseFile: null,
    });
  });

  it.each([404, 422])(
    "finds nothing for a checkout the WebAPI answers %s for",
    async (status) => {
      apiClient.commerce.loadSelfHostedCheckoutResult.mockRejectedValue(
        makeApiError(status),
      );

      expect(await page.loader(loaderArgs(`${PATH}?session_id=nope`))).toEqual({
        found: false,
      });
    },
  );

  it("fails on any other error", async () => {
    apiClient.commerce.loadSelfHostedCheckoutResult.mockRejectedValue(
      makeApiError(500),
    );

    await expect(
      page.loader(loaderArgs(`${PATH}?session_id=cs_1`)),
    ).rejects.toBeDefined();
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

describe("the page one lands on after paying, shown", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  function show(loaded: object | (() => object)) {
    return renderRoute(page, {
      path: PATH,
      loader: () => (typeof loaded === "function" ? loaded() : loaded),
    });
  }

  it("says the link is not one Stripe sent", async () => {
    show({ found: false });

    expect(
      await screen.findByText(/This page needs the link Stripe sent you back/u),
    ).toBeTruthy();
  });

  it.each([
    [SelfHostedCheckoutState.NOT_PAID, /The payment was not completed/u],
    [SelfHostedCheckoutState.REFUNDED, /This payment was refunded/u],
  ])("says what became of a payment that is %s", async (state, text) => {
    show({ found: true, state, licenseFile: null });

    expect(await screen.findByText(text)).toBeTruthy();
  });

  it("hands over the license once it is ready", async () => {
    show({
      found: true,
      state: SelfHostedCheckoutState.READY,
      licenseFile: {
        file_name: "thrive.license",
        text: "LICENSE TEXT",
        licensee_name: "Acme",
        ends_at: "2027-06-15T00:00:00Z",
      },
    });

    expect(
      await screen.findByText(/Thank you! Here is your license for Acme/u),
    ).toBeTruthy();
    const download = screen.getByRole("link", {
      name: "Download thrive.license",
    });
    expect(download.getAttribute("href")).toBe(
      "data:text/plain;charset=utf-8,LICENSE%20TEXT",
    );
    expect(download.getAttribute("download")).toBe("thrive.license");
  });

  it("asks again while the payment is confirmed, until the license is there", async () => {
    let asked = 0;
    show(() => {
      asked += 1;
      return asked < 2
        ? { found: true, state: SelfHostedCheckoutState.WAITING }
        : {
            found: true,
            state: SelfHostedCheckoutState.READY,
            licenseFile: {
              file_name: "thrive.license",
              text: "LICENSE TEXT",
              licensee_name: null,
              ends_at: "2027-06-15T00:00:00Z",
            },
          };
    });

    expect(
      await screen.findByText(/Your payment is being confirmed/u),
    ).toBeTruthy();
    expect(
      await screen.findByText(/Thank you! Here is your license,/u, undefined, {
        timeout: 4000,
      }),
    ).toBeTruthy();
  });

  it("stops asking after a while, and says the license will come by email", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    let asked = 0;
    show(() => {
      asked += 1;
      return { found: true, state: SelfHostedCheckoutState.WAITING };
    });

    // A poll every two seconds, thirty at most.
    const gaveUp = () =>
      screen.queryByText(/the license is taking longer than expected/u);
    for (let i = 0; i < 1000 && gaveUp() === null; i++) {
      await vi.advanceTimersByTimeAsync(250);
    }

    expect(gaveUp()).not.toBeNull();
    const after = asked;
    await vi.advanceTimersByTimeAsync(10000);
    expect(asked).toBe(after);
    expect(after).toBe(31);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error looking up your license! Please try again!",
  });
});
