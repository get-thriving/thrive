import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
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

import * as page from "~/routes/app/public/store/self-hosted";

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
    expect(await page.loader(loaderArgs(PATH))).toBeNull();
  });

  it("goes to Stripe's checkout for the licensee, and back to the store", async () => {
    await expectPost(page.action, {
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

    expect(
      await page.action(actionArgs(PATH, { licenseeName: "x" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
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

describe("the self-hosted store, shown", () => {
  it("posts whom the license is for", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: null,
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Licensed to"), "Acme");
    await user.click(screen.getByRole("button", { name: "Buy a license" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "buy", licenseeName: "Acme" });
  });

  it("says what is wrong with what was filled in", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: null,
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: "Something is off.",
        fieldErrors: {},
      }).action,
    });

    await user.click(
      await screen.findByRole("button", { name: "Buy a license" }),
    );

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error starting the purchase! Please try again!",
  });
});
