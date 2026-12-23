// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/public/store/self-hosted";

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

const PATH = "/app/public/store/self-hosted";

describe("buying a self-hosted license", () => {
  it("shows the form", async () => {
    expect(await loader(loaderArgs(PATH))).toBeNull();
  });

  it("goes to Stripe's checkout for the licensee, and back to the store", async () => {
    await expectPost(action, {
      path: PATH,
      form: { licenseeName: "  Acme  " },
      calls: "commerce.startSelfHostedCheckout",
      with: {
        licensee_name: "Acme",
        success_url:
          "https://app.example.com/app/public/store/self-hosted/success",
        cancel_url: "https://app.example.com/app/public/store/self-hosted",
      },
      returns: { url: "https://checkout.stripe.example/s" },
      to: "https://checkout.stripe.example/s",
    });
  });

  it("says what the WebAPI refused", async () => {
    apiClient.commerce.startSelfHostedCheckout.mockRejectedValue(
      makeApiError(422, validationErrorBody("licensee_name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { licenseeName: "x" }))).toMatchObject(
      {
        theType: "some-error-no-data",
      },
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
      await expect(loader(loaderArgs(PATH))).rejects.toMatchObject({
        status: 404,
      });
    });
  });
});
