// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/public/store/self-hosted-success";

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
      expect(await loader(loaderArgs(`${PATH}${query}`))).toEqual({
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

    expect(await loader(loaderArgs(`${PATH}?session_id=%20cs_1%20`))).toEqual({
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

    expect(await loader(loaderArgs(`${PATH}?session_id=cs_1`))).toMatchObject({
      licenseFile: null,
    });
  });

  it.each([404, 422])(
    "finds nothing for a checkout the WebAPI answers %s for",
    async (status) => {
      apiClient.commerce.loadSelfHostedCheckoutResult.mockRejectedValue(
        makeApiError(status),
      );

      expect(await loader(loaderArgs(`${PATH}?session_id=nope`))).toEqual({
        found: false,
      });
    },
  );

  it("fails on any other error", async () => {
    apiClient.commerce.loadSelfHostedCheckoutResult.mockRejectedValue(
      makeApiError(500),
    );

    await expect(
      loader(loaderArgs(`${PATH}?session_id=cs_1`)),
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
      await expect(loader(loaderArgs(PATH))).rejects.toMatchObject({
        status: 404,
      });
    });
  });
});
