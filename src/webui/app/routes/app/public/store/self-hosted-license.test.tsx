// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/public/store/self-hosted-license";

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

const PATH = "/app/public/store/self-hosted/license";

describe("asking for a self-hosted license again", () => {
  it("shows the form", async () => {
    expect(await loader(loaderArgs(PATH))).toBeNull();
  });

  it("emails the license and says it was asked for", async () => {
    await expectPost(action, {
      path: PATH,
      form: { emailAddress: "ada@example.com" },
      calls: "commerce.emailMyLicense",
      with: { email_address: "ada@example.com" },
      to: "/app/public/store/self-hosted/license?asked=1",
    });
  });

  it("says what the WebAPI refused", async () => {
    apiClient.commerce.emailMyLicense.mockRejectedValue(
      makeApiError(422, validationErrorBody("email_address", "Not an email")),
    );

    expect(await action(actionArgs(PATH, { emailAddress: "x" }))).toMatchObject(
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
      await expect(
        action(actionArgs(PATH, { emailAddress: "ada@example.com" })),
      ).rejects.toMatchObject({ status: 404 });
    });
  });
});
